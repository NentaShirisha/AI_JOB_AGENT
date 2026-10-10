from rest_framework import serializers

from .models import Application, ApplicationQuestion


class ApplicationQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationQuestion
        fields = ("id", "question", "generated_answer", "candidate_answer", "approved")
        read_only_fields = ("id", "generated_answer")


class ApplicationQuestionUpdateSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField()

    class Meta:
        model = ApplicationQuestion
        fields = ("id", "candidate_answer", "approved")


class ApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    company = serializers.CharField(source="job.company", read_only=True)
    questions = ApplicationQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Application
        fields = (
            "id", "job", "job_title", "company", "resume", "resume_version", "status",
            "cover_letter", "preparation_data", "preparation_error", "source", "applied_at",
            "notes", "questions", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "job_title", "company", "resume_version", "status", "preparation_error",
            "source", "applied_at", "questions", "created_at", "updated_at",
        )


class ApplicationUpdateSerializer(serializers.ModelSerializer):
    questions = ApplicationQuestionUpdateSerializer(many=True, required=False)
    status = serializers.ChoiceField(choices=Application.Status.choices, required=False)

    class Meta:
        model = Application
        fields = ("cover_letter", "preparation_data", "notes", "questions", "status")

    def update(self, instance, validated_data):
        questions = validated_data.pop("questions", None)
        instance = super().update(instance, validated_data)
        if questions is not None:
            for question_data in questions:
                question = ApplicationQuestion.objects.filter(
                    application=instance, id=question_data.get("id")
                ).first()
                if question:
                    question.candidate_answer = question_data.get("candidate_answer", "")
                    question.approved = question_data.get("approved", False)
                    question.save(update_fields=["candidate_answer", "approved", "updated_at"])
        return instance
