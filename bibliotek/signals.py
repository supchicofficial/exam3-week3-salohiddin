from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User, Group


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        reader_group, created = Group.objects.get_or_create(name="Читатель")
        instance.groups.add(reader_group)