from django.contrib import admin

from .models import ChatSession, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("direction", "text", "created_at")
    can_delete = False


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("telegram_user_id", "username", "first_name", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("telegram_user_id", "username", "first_name")
    readonly_fields = ("created_at", "updated_at")
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("session", "direction", "short_text", "created_at")
    list_filter = ("direction",)
    search_fields = ("text", "session__username")
    readonly_fields = ("created_at",)

    @admin.display(description="Текст")
    def short_text(self, obj):
        return obj.text[:80]
