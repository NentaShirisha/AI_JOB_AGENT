from rest_framework import serializers


class AnalyticsSerializer(serializers.Serializer):
    jobs_discovered = serializers.IntegerField()
    jobs_matched = serializers.IntegerField()
    high_matches = serializers.IntegerField()
    applications_prepared = serializers.IntegerField()
    applications_submitted = serializers.IntegerField()
    interviews = serializers.IntegerField()
    rejections = serializers.IntegerField()
    offers = serializers.IntegerField()
    response_rate = serializers.FloatField()
    interview_rate = serializers.FloatField()
    status_breakdown = serializers.DictField()
