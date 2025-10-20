import os
from django.db import models
from django.contrib.auth.models import User

import os
from django.db import models
from django.contrib.auth.models import User

class MonitoredFolder(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    path = models.CharField(max_length=500)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'path']

    def __str__(self):
        return f"{self.name} ({self.path})"

    def get_files_count(self):
        try:
            if os.path.exists(self.path) and os.path.isdir(self.path):
                return len([f for f in os.listdir(self.path) if os.path.isfile(os.path.join(self.path, f))])
            return 0
        except (PermissionError, OSError):
            return 0

    def get_folder_size(self):
        """Calculate total size of folder in bytes"""
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(self.path):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.isfile(filepath):
                        total_size += os.path.getsize(filepath)
            return total_size
        except (PermissionError, OSError):
            return 0

class FileMetadata(models.Model):
    name = models.CharField(max_length=255)
    path = models.TextField()
    size = models.BigIntegerField()
    file_type = models.CharField(max_length=50)
    modified_date = models.DateTimeField()
    folder = models.ForeignKey(MonitoredFolder, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-modified_date']

    def __str__(self):
        return self.name

    def get_absolute_path(self):
        return self.path

    def get_file_extension(self):
        return os.path.splitext(self.name)[1].lower()
