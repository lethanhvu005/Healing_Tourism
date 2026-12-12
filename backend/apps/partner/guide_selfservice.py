"""Owner profile editing, original DB photos, and explicit admin account linking."""
from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.utils.text import slugify
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.content.services import image_bytes
from apps.identity.models import User
from apps.identity.permissions import IsAuthenticatedUser, IsAdminOrSuperAdminUser, record_security_audit, require_authenticated
from apps.partner.guide_services import public_guides_queryset, serialize_public_guide_detail
from apps.partner.models import GuideImage, GuideProfile, GuideSpecialty
from config.exceptions import DomainError
from config.schema_helpers import shape, Text, StatusResponse
from config.text_utils import normalize_vietnamese

ImageData = shape('GuideStoredImage', id=serializers.UUIDField(), url=Text(), kind=Text())
ImageEnvelope = shape('GuideStoredImageResponse', data=ImageData())
class OwnGuideData(serializers.Serializer):
    id = serializers.UUIDField()
    slug = serializers.CharField()
    fullName = serializers.CharField()
    title = serializers.CharField(allow_blank=True)
    shortBio = serializers.CharField(allow_blank=True)
    bio = serializers.CharField(allow_blank=True)
    avatarUrl = serializers.CharField(allow_blank=True)
    coverImageUrl = serializers.CharField(allow_blank=True)
    languages = serializers.ListField(child=serializers.CharField())
    operatingRegions = serializers.ListField(child=serializers.CharField())
    skills = serializers.ListField(child=serializers.CharField())
    specialties = serializers.ListField(child=serializers.CharField())
    experienceYears = serializers.IntegerField()
    verificationStatus = serializers.CharField()
    isActive = serializers.BooleanField()
    canEdit = serializers.BooleanField()
    galleryUrls = serializers.ListField(child=serializers.CharField())
    images = ImageData(many=True)
OwnGuideResponse = shape('OwnGuideResponse', data=OwnGuideData(allow_null=True))

class OwnGuideInput(serializers.Serializer):
    fullName = serializers.CharField(max_length=200, required=False)
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    shortBio = serializers.CharField(max_length=500, required=False, allow_blank=True)
    bio = serializers.CharField(max_length=10000, required=False, allow_blank=True)
    languages = serializers.ListField(child=serializers.CharField(max_length=60), max_length=20, required=False)
    operatingRegions = serializers.ListField(child=serializers.CharField(max_length=100), max_length=30, required=False)
    skills = serializers.ListField(child=serializers.CharField(max_length=120), max_length=30, required=False)
    specialties = serializers.ListField(child=serializers.CharField(max_length=120), max_length=20, required=False)
    experienceYears = serializers.IntegerField(min_value=0, max_value=80, required=False)

    def validate(self, attrs):
        unknown = set(self.initial_data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError({key: 'Không được chỉnh sửa trường này.' for key in sorted(unknown)})
        return attrs

class GuidePhotoInput(serializers.Serializer):
    image = serializers.FileField()
    kind = serializers.ChoiceField(choices=['AVATAR','COVER','GALLERY'])

class LinkAccountInput(serializers.Serializer):
    userId = serializers.UUIDField(allow_null=True)


def missing():
    raise DomainError(detail='Không tìm thấy hồ sơ hướng dẫn viên.', code='RESOURCE_NOT_FOUND', status_code=404)


def own_guide(request, *, lock=False):
    qs = GuideProfile.objects.filter(user=request.user)
    if lock: qs = qs.select_for_update(of=('self',))
    guide = qs.first()
    if not guide: missing()
    return guide


def image_url(image):
    return f'/api/v1/guides/images/{image.pk}/'


def own_data(guide):
    data = serialize_public_guide_detail(guide)
    data['canEdit'] = True
    data['images'] = [{'id':str(image.pk),'url':image_url(image),'kind':image.kind} for image in guide.stored_images.defer('data')]
    return data


def private_response(data, *, status=200):
    response = Response(data, status=status)
    response['Cache-Control'] = 'private, no-store'
    return response


def update_fields(guide, data):
    for source, target in {'fullName':'full_name','title':'title','shortBio':'short_bio','bio':'bio','languages':'languages','operatingRegions':'operating_regions','skills':'skills','experienceYears':'experience_years'}.items():
        if source in data: setattr(guide, target, data[source])
    guide.save()
    if 'specialties' in data:
        rows = []
        for name in dict.fromkeys(data['specialties']):
            key = slugify(normalize_vietnamese(name))[:120]
            if not key: raise serializers.ValidationError({'specialties':'Tên chuyên môn không hợp lệ.'})
            row, _ = GuideSpecialty.objects.get_or_create(slug=key, defaults={'name':name})
            rows.append(row)
        guide.specialties.set(rows)
    guide._prefetched_objects_cache = {}


class OwnGuideView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'

    @extend_schema(operation_id='guide_self_read', responses=OwnGuideResponse)
    def get(self, request):
        guide = GuideProfile.objects.filter(user=request.user).prefetch_related('specialties').first()
        return private_response({'data':own_data(guide) if guide else None})

    @extend_schema(operation_id='guide_self_create', request=OwnGuideInput, responses={201:OwnGuideResponse})
    @transaction.atomic
    def post(self, request):
        form = OwnGuideInput(data=request.data); form.is_valid(raise_exception=True)
        User.objects.select_for_update().get(pk=request.user.pk)
        if GuideProfile.objects.filter(user=request.user).exists():
            raise DomainError(detail='Bạn đã có hồ sơ hướng dẫn viên.',code='GUIDE_PROFILE_EXISTS',status_code=409)
        if not form.validated_data.get('fullName'):
            raise serializers.ValidationError({'fullName':'Vui lòng nhập họ tên.'})
        guide = GuideProfile.objects.create(user=request.user, full_name=form.validated_data['fullName'], verification_status='UNVERIFIED')
        update_fields(guide, form.validated_data)
        record_security_audit(request,'GUIDE_SELF_CREATED','GuideProfile',str(guide.pk))
        return private_response({'data':own_data(guide)},status=201)

    @extend_schema(operation_id='guide_self_update', request=OwnGuideInput, responses=OwnGuideResponse)
    @transaction.atomic
    def patch(self, request):
        guide = own_guide(request,lock=True)
        form = OwnGuideInput(data=request.data); form.is_valid(raise_exception=True)
        update_fields(guide,form.validated_data)
        record_security_audit(request,'GUIDE_SELF_UPDATED','GuideProfile',str(guide.pk),{'fields':list(form.validated_data)})
        return private_response({'data':own_data(guide)})


class OwnGuideImageUploadView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'

    @extend_schema(operation_id='guide_self_image_upload', request={'multipart/form-data':GuidePhotoInput}, responses={201:ImageEnvelope})
    @transaction.atomic
    def post(self,request):
        guide = own_guide(request,lock=True)
        form = GuidePhotoInput(data=request.data); form.is_valid(raise_exception=True)
        kind = form.validated_data['kind']
        if kind == 'GALLERY' and len(guide.gallery_urls) >= 12:
            raise serializers.ValidationError('Tối đa 12 ảnh hoạt động.')
        blob,mime = image_bytes(form.validated_data['image'])
        if kind != 'GALLERY': guide.stored_images.filter(kind=kind).delete()
        image = GuideImage.objects.create(guide=guide,kind=kind,data=blob,content_type=mime)
        url = image_url(image)
        if kind == 'AVATAR': guide.avatar_url = url
        elif kind == 'COVER': guide.cover_image_url = url
        else: guide.gallery_urls = [*guide.gallery_urls,url]
        guide.save()
        record_security_audit(request,'GUIDE_PHOTO_UPLOADED','GuideImage',str(image.pk),{'kind':kind})
        return private_response({'data':{'id':str(image.pk),'url':url,'kind':kind}},status=201)


class OwnGuideImageDeleteView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'

    @extend_schema(operation_id='guide_self_image_delete', responses=StatusResponse)
    @transaction.atomic
    def delete(self,request,image_id):
        guide = own_guide(request,lock=True)
        image = guide.stored_images.defer('data').filter(pk=image_id).first()
        if not image: missing()
        url=image_url(image)
        if guide.avatar_url==url: guide.avatar_url=''
        if guide.cover_image_url==url: guide.cover_image_url=''
        guide.gallery_urls=[value for value in guide.gallery_urls if value!=url]
        guide.save(); image.delete()
        record_security_audit(request,'GUIDE_PHOTO_DELETED','GuideImage',str(image_id))
        return private_response({'status':'DELETED'})


class GuideStoredImageView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(operation_id='guide_photo_read', responses={(200,mime):bytes for mime in ['image/jpeg','image/png','image/webp']})
    def get(self,request,image_id):
        image=GuideImage.objects.defer('data').select_related('guide').filter(pk=image_id).first()
        if not image: missing()
        guide=image.guide
        public=public_guides_queryset().filter(pk=guide.pk).exists()
        if public and guide.user_id:
            public=User.objects.filter(pk=guide.user_id,is_active=True,is_deleted=False).exists()
        owner=request.user.is_authenticated and guide.user_id==request.user.pk
        if not public and request.user.is_authenticated:
            require_authenticated(request)
        if not public and not owner:
            if request.user.is_authenticated and request.user.role in ('ADMIN','SUPER_ADMIN'):
                IsAdminOrSuperAdminUser().has_permission(request,self)
            elif request.user.is_authenticated and request.user.role=='PARTNER' and guide.partner_id and guide.partner.user_id==request.user.pk:
                pass
            else: missing()
        response=HttpResponse(bytes(image.data),content_type=image.content_type)
        response['Cache-Control']='private, no-cache'
        response['X-Content-Type-Options']='nosniff'
        return response


class GuideAccountLinkView(APIView):
    permission_classes=[IsAdminOrSuperAdminUser]

    @extend_schema(operation_id='guide_account_link', request=LinkAccountInput, responses=StatusResponse)
    @transaction.atomic
    def post(self,request,guide_id):
        form=LinkAccountInput(data=request.data);form.is_valid(raise_exception=True)
        user_id=form.validated_data['userId']
        if user_id:
            user=User.objects.select_for_update().filter(pk=user_id,is_active=True,is_deleted=False).first()
            if not user: raise serializers.ValidationError({'userId':'Tài khoản không tồn tại hoặc không hoạt động.'})
            if GuideProfile.objects.filter(user_id=user_id).exclude(pk=guide_id).exists():
                raise DomainError(detail='Tài khoản đã liên kết hồ sơ khác.',code='GUIDE_ACCOUNT_LINKED',status_code=409)
        guide=GuideProfile.objects.select_for_update().filter(pk=guide_id).first()
        if not guide: missing()
        guide.user_id=user_id;guide.save(update_fields=['user','updated_at'])
        record_security_audit(request,'GUIDE_ACCOUNT_LINKED','GuideProfile',str(guide.pk),{'user_id':str(user_id) if user_id else None})
        return private_response({'status':'LINKED' if user_id else 'UNLINKED'})
