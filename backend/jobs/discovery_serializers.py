from rest_framework import serializers


POSTED_WITHIN_CHOICES = ("1", "3", "7", "30", "any")


class JobSearchFiltersSerializer(serializers.Serializer):
    posted_within = serializers.ChoiceField(choices=POSTED_WITHIN_CHOICES, required=False, default="30")
    sort = serializers.ChoiceField(choices=("relevance", "date"), required=False, default="relevance")

    def validate(self, attrs):
        attrs["max_age_days"] = None if attrs["posted_within"] == "any" else int(attrs["posted_within"])
        return attrs


class JobSearchSerializer(JobSearchFiltersSerializer):
    query = serializers.CharField(max_length=120, trim_whitespace=True)
    location = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    remote_only = serializers.BooleanField(required=False, default=False)


class JobDiscoverySerializer(serializers.Serializer):
    source = serializers.ChoiceField(choices=("greenhouse", "lever"))
    identifier = serializers.CharField(max_length=255)
