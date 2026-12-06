from django.contrib import admin
from .models import CustomUser, Complaint, Feedback, Notification

admin.site.register(CustomUser)
admin.site.register(Complaint)
admin.site.register(Feedback)
admin.site.register(Notification)

