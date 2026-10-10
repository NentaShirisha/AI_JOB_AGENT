from rest_framework import serializers

from .models import Job, JobPreference


class StringListField(serializers.ListField):
    child = serializers.CharField(trim_whitespace=True, allow_blank=False)


class JobPreferenceSerializer(serializers.ModelSerializer):
    preferred_roles = StringListField(required=False)
    preferred_locations = StringListField(required=False)
    preferred_skills = StringListField(required=False)
    excluded_companies = StringListField(required=False)

    class Meta:
        model = JobPreference
        exclude = ("candidate",)
        read_only_fields = ("created_at", "updated_at")

    def validate(self, attrs):
        minimum_salary = attrs.get("minimum_salary")
        maximum_salary = attrs.get("maximum_salary")
        if minimum_salary is not None and maximum_salary is not None and minimum_salary > maximum_salary:
            raise serializers.ValidationError("Minimum salary cannot exceed maximum salary.")
        minimum_experience = attrs.get("minimum_experience")
        maximum_experience = attrs.get("maximum_experience")
        if minimum_experience is not None and maximum_experience is not None and minimum_experience > maximum_experience:
            raise serializers.ValidationError("Minimum experience cannot exceed maximum experience.")
        return attrs


class JobSerializer(serializers.ModelSerializer):
    source = serializers.CharField(read_only=True)
    created_by = serializers.IntegerField(source="created_by_id", read_only=True)
    skills = StringListField(required=False)

    class Meta:
        model = Job
        fields = (
            "id",
            "title",
            "company",
            "description",
            "location",
            "salary_min",
            "salary_max",
            "experience_required",
            "remote",
            "url",
            "source",
            "posted_at",
            "skills",
            "created_by",
            "created_at",
        )
        read_only_fields = ("created_at",)

    def validate(self, attrs):
        salary_min = attrs.get("salary_min")
        salary_max = attrs.get("salary_max")
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            raise serializers.ValidationError("Minimum salary cannot exceed maximum salary.")
        return attrs
