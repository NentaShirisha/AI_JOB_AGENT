from rest_framework import serializers

from ai.resume_schema import empty_resume_document, validate_resume_document

from .models import Resume


class ResumeListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = (
            "id",
            "original_filename",
            "version",
            "extracted_text",
            "text_extracted",
            "extraction_warning",
            "extraction_error",
            "parse_status",
            "parse_error",
            "created_at",
            "updated_at",
        )


class ResumeDetailSerializer(serializers.ModelSerializer):
    parsed_data = serializers.JSONField(required=False, allow_null=True)

    class Meta:
        model = Resume
        fields = (
            "id",
            "original_filename",
            "version",
            "extracted_text",
            "parsed_data",
            "text_extracted",
            "extraction_warning",
            "extraction_error",
            "parse_status",
            "parse_error",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "original_filename",
            "version",
            "extracted_text",
            "text_extracted",
            "extraction_warning",
            "extraction_error",
            "parse_status",
            "parse_error",
            "created_at",
            "updated_at",
        )


class ResumeProfileUpdateSerializer(serializers.Serializer):
    parsed_data = serializers.JSONField()

    def validate_parsed_data(self, value):
        return validate_resume_document(value)


class ResumeUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
