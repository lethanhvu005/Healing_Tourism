"""PostgreSQL regressions for original comment media and shared visibility."""
import io
import pytest
from PIL import Image
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APIClient
from apps.content.models import CommunityPost, CommunityComment, CommunityCommentImage
from apps.identity.models import User
from apps.partner.models import GuideProfile, GuideImage
from tests.test_operations import client_for

pytestmark = pytest.mark.django_db


def original():
    stream=io.BytesIO()
    Image.new('RGB',(23,17),'green').save(stream,format='PNG')
    return stream.getvalue()


def upload():
    return SimpleUploadedFile('original.png',original(),content_type='image/png')


@pytest.fixture
def context():
    cache.clear()
    owner=User.objects.create_user(email='photo-owner@example.test')
    other=User.objects.create_user(email='photo-reader@example.test')
    post=CommunityPost.objects.create(author=owner,body='A public stored journey',status='PUBLISHED')
    return owner,other,post


def test_image_only_comment_preserves_bytes_and_round_trips(context):
    owner,other,post=context
    client=client_for(owner)
    response=client.post(f'/api/v1/community/posts/{post.pk}/comments/',{'images':[upload()]},format='multipart')
    assert response.status_code==201,response.data
    row=CommunityComment.objects.get(pk=response.data['data']['id'])
    assert row.body==''
    image=CommunityCommentImage.objects.get(comment=row)
    assert bytes(image.data)==original()
    url=response.data['data']['images'][0]['url']
    assert APIClient().get(url).content==original()
    assert 'private' in APIClient().get(url)['Cache-Control']
    fresh=APIClient().get(f'/api/v1/community/posts/{post.pk}/comments/').data['data']
    assert fresh[0]['images'][0]['url']==url
    assert client_for(other).delete(f'/api/v1/community/comments/{row.pk}/').status_code==403
    assert client.delete(f'/api/v1/community/comments/{row.pk}/').status_code==200
    assert APIClient().get(url).status_code==404
    assert client.get(url).status_code==404


@pytest.mark.parametrize('kind',['invalid','too_many','empty'])
def test_bad_comment_upload_rolls_back_rows_and_counter(context,kind):
    owner,_,post=context
    payload={} if kind=='empty' else {'images':([SimpleUploadedFile('fake.png',b'<script>x</script>',content_type='image/png')] if kind=='invalid' else [upload() for _ in range(5)])}
    response=client_for(owner).post(f'/api/v1/community/posts/{post.pk}/comments/',payload,format='multipart')
    assert response.status_code==400,response.data
    post.refresh_from_db()
    assert post.comments_count==0
    assert not CommunityComment.objects.exists() and not CommunityCommentImage.objects.exists()


@pytest.mark.parametrize('blocked',['hidden_post','hidden_comment','deleted_author','inactive_author','demo_post'])
def test_comment_photo_visibility_matches_parent_and_author(context,blocked):
    owner,_,post=context
    comment=CommunityComment.objects.create(post=post,author=owner,body='',status='PUBLISHED')
    image=CommunityCommentImage.objects.create(comment=comment,data=original(),content_type='image/png')
    if blocked=='hidden_post': post.status='HIDDEN';post.save()
    if blocked=='hidden_comment': comment.status='HIDDEN';comment.save()
    if blocked=='deleted_author': owner.is_deleted=True;owner.save()
    if blocked=='inactive_author': owner.is_active=False;owner.save()
    if blocked=='demo_post': post.is_demo_data=True;post.save()
    with override_settings(ALLOW_DEMO_DATA=False):
        assert APIClient().get(f'/api/v1/community/comment-images/{image.pk}/').status_code==404


def test_private_comment_photo_requires_mfa_for_admin_preview(context):
    owner,_,post=context
    post.status='HIDDEN';post.save()
    comment=CommunityComment.objects.create(post=post,author=owner,body='hidden comment')
    image=CommunityCommentImage.objects.create(comment=comment,data=original(),content_type='image/png')
    operator=User.objects.create_user(email='photo-moderator@example.test',role='ADMIN')
    url=f'/api/v1/community/comment-images/{image.pk}/'
    assert client_for(operator,False).get(url).status_code==403
    assert client_for(operator,True).get(url).content==original()


def test_invalid_parent_uuid_returns_validation_error_without_writes(context):
    owner,_,post=context
    response=client_for(owner).post(f'/api/v1/community/posts/{post.pk}/comments/',{'body':'A reply','parentId':'not-a-uuid'},format='json')
    assert response.status_code==400,response.data
    assert not CommunityComment.objects.exists()


def test_deactivated_guide_account_hides_profile_and_original_photo(context):
    owner,_,_=context
    guide=GuideProfile.objects.create(user=owner,full_name='Public guide',is_active=True)
    image=GuideImage.objects.create(guide=guide,kind='COVER',data=original(),content_type='image/png')
    url=f'/api/v1/guides/images/{image.pk}/'
    assert APIClient().get(url).status_code==200
    owner.is_active=False;owner.save()
    assert APIClient().get(url).status_code==404
    assert APIClient().get(f'/api/v1/guides/{guide.slug}/').status_code==404
