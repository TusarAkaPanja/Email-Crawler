from django.db import models
from accounts.models import User, Organization
import uuid
import time

# Create your models here.

# Create connection key model
# class ConnectionKey(models.Model):
#     """
#     Connection key model for websocket connections
#     """
    
#     id = models.AutoField(primary_key=True)
#     uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
#     key = models.CharField(max_length=255, unique=True)
#     user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='connection_keys')
#     organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='connection_keys')
#     is_active = models.BooleanField(default=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         verbose_name = 'Connection Key'
#         verbose_name_plural = 'Connection Keys'
#         db_table = 'connection_keys'


#     def __str__(self):
#         return f"{self.user.email} - {self.organization.name} - {self.created_at}"
    
#     def save(self, *args, **kwargs):
#         if not self.key:
#             self.key = str(uuid.uuid4()) + str(int(time.time()))
#             self.key = self.key[:128]
#             self.key = self.key.encode('utf-8').hex()
#         super().save(*args, **kwargs)
    

    