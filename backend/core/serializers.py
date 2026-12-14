from django.core import signing
from rest_framework import serializers
from .models import StoryEntry, UserProfile

class StoryEntrySerializer(serializers.ModelSerializer):
    audio_file = serializers.FileField(required=False, allow_null=True, write_only=True)
    photo = serializers.ImageField(required=False, allow_null=True, write_only=True)
    audio_url = serializers.SerializerMethodField()
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = StoryEntry
        fields = ("id", "prompt_title", "transcript", "audio_file", "photo", "audio_url", "photo_url", "qr_slug", "created_at")
        read_only_fields = ("id", "audio_url", "photo_url", "qr_slug", "created_at")

    def _media_url(self, obj, kind):
        field = getattr(obj, kind)
        request = self.context.get("request")
        if not field or not request:
            return ""
        signed = signing.dumps({"story_id": obj.pk, "user_id": obj.user_id, "kind": kind}, salt="momento-private-story-media")
        url = f"/api/stories/{obj.pk}/media/{kind}/?token={signed}"
        return request.build_absolute_uri(url)

    def get_audio_url(self, obj):
        return self._media_url(obj, "audio_file")

    def get_photo_url(self, obj):
        return self._media_url(obj, "photo")

    def validate_audio_file(self, value):
        if value and value.size > 25 * 1024 * 1024:
            raise serializers.ValidationError("Audio recordings must be 25 MB or smaller.")
        return value

    def validate_photo(self, value):
        if value and value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("Story photos must be 10 MB or smaller.")
        return value


class UserProfileSerializer(serializers.ModelSerializer):
    name = serializers.CharField(write_only=True, required=False, max_length=150)
    email = serializers.EmailField(source="user.email", read_only=True)
    avatar = serializers.ImageField(required=False, allow_null=True, write_only=True)
    avatar_url = serializers.SerializerMethodField()
    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ("name", "email", "phone_number", "address_line_1", "address_line_2", "city", "state_region", "postal_code", "country", "avatar", "avatar_url", "email_verified", "updated_at")
        read_only_fields = ("avatar_url", "email_verified", "updated_at")
        extra_kwargs = {"avatar": {"required": False, "allow_null": True}}

    def validate_avatar(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Profile photos must be 5 MB or smaller.")
        return value

    def get_avatar_url(self, obj):
        if not obj.avatar:
            return ""
        request = self.context.get("request")
        if not request:
            return ""
        signed = signing.dumps({"user_id": obj.user_id}, salt="momento-private-profile-avatar")
        return request.build_absolute_uri(f"/api/auth/profile/avatar/?token={signed}")

    def get_email_verified(self, obj):
        return bool(obj.email_verified_at)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["name"] = instance.user.get_full_name() or instance.user.username
        return data

    def update(self, instance, validated_data):
        name = validated_data.pop("name", None)
        if name is not None:
            first, _, last = name.strip().partition(" ")
            instance.user.first_name = first
            instance.user.last_name = last
            instance.user.save(update_fields=("first_name", "last_name"))
        return super().update(instance, validated_data)
