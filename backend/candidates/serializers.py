from rest_framework import serializers

from .models import Candidate, CandidateSkill, Education, Experience


class CandidateSkillSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = CandidateSkill
        fields = ("id", "skill", "category", "proficiency")


class ExperienceSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = Experience
        fields = (
            "id",
            "company",
            "designation",
            "start_date",
            "end_date",
            "description",
            "technologies",
        )


class EducationSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = Education
        fields = (
            "id",
            "degree",
            "institution",
            "specialization",
            "start_year",
            "end_year",
        )


class CandidateSerializer(serializers.ModelSerializer):
    skills = CandidateSkillSerializer(many=True, required=False)
    experiences = ExperienceSerializer(many=True, required=False)
    education = EducationSerializer(many=True, required=False)

    class Meta:
        model = Candidate
        fields = (
            "id",
            "full_name",
            "email",
            "phone",
            "location",
            "linkedin_url",
            "github_url",
            "portfolio_url",
            "years_of_experience",
            "current_designation",
            "current_company",
            "skills",
            "experiences",
            "education",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")

    def _sync_nested(self, instance, relation_name, model_cls, data_list, fk_field="candidate"):
        existing = {item.id: item for item in getattr(instance, relation_name).all()}
        keep_ids = set()
        for item_data in data_list:
            item_id = item_data.get("id")
            if item_id and item_id in existing:
                obj = existing[item_id]
                for key, value in item_data.items():
                    if key != "id":
                        setattr(obj, key, value)
                obj.save()
                keep_ids.add(item_id)
            else:
                payload = {k: v for k, v in item_data.items() if k != "id"}
                model_cls.objects.create(**{fk_field: instance}, **payload)
        for obj_id, obj in existing.items():
            if obj_id not in keep_ids:
                obj.delete()

    def update(self, instance, validated_data):
        skills_data = validated_data.pop("skills", None)
        experiences_data = validated_data.pop("experiences", None)
        education_data = validated_data.pop("education", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if skills_data is not None:
            self._sync_nested(instance, "skills", CandidateSkill, skills_data)
        if experiences_data is not None:
            self._sync_nested(instance, "experiences", Experience, experiences_data)
        if education_data is not None:
            self._sync_nested(instance, "education", Education, education_data)

        return instance
