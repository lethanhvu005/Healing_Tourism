from rest_framework import serializers as s
from config.schema_helpers import shape, Text, Integer, Boolean

SafetySummary = shape('TourSafetySummary', fitnessLevel=Text(), minAge=Integer(), maxAge=Integer(), requireGuardianConsent=Boolean(), organizerVerified=Boolean())
CoverImage = shape('TourCoverImage', url=Text(), altText=Text(), width=Integer(), height=Integer())
NextDeparture = shape('NextOpenDeparture', departureId=s.UUIDField(), startDate=s.DateField(), remainingSeats=Integer())
TourPartner = shape('TourPublicPartner', id=s.UUIDField(), companyName=Text(), company_name=Text(), travelLicenseNo=Text(), verificationStatus=Text())
SafetyRequirements = shape('TourSafetyRequirements', fitnessLevel=Text(), minAge=Integer(), maxAge=Integer(), requireGuardianConsent=Boolean(),
    verifiedOrganizer=Boolean(), supervisorRatio=Text(), insuranceIncluded=Boolean(), weatherAlertActive=Boolean(), emergencyContact=Text(),
    weatherCancellationPolicy=Text(), medicalDisclaimer=Text())
