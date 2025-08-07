from django.db import models
from accounts.models import User, UserSession
import uuid

# Template Engine Models

class Template(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    is_global = models.BooleanField(default=False) # for external sharing
    is_shared = models.BooleanField(default=False) # for internal use only
    category = models.CharField(max_length=100, blank=True, null=True)  # For template categorization
    tags = models.JSONField(default=list, blank=True)  # For template tagging
    usage_count = models.PositiveIntegerField(default=0)  # For tracking popularity
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)  # For ordering by rating
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_templates')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_templates')

    class Meta:
        verbose_name = 'Template'
        verbose_name_plural = 'Templates'
        db_table = 'templates'
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['is_active']),
            models.Index(fields=['is_deleted']),
            models.Index(fields=['is_global']),
            models.Index(fields=['is_shared']),
            models.Index(fields=['category']),
            models.Index(fields=['usage_count']),
            models.Index(fields=['average_rating']),
        ]

    def __str__(self):
        return f"{self.name} ({self.uuid})"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)

class TemplateSection(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    template = models.ForeignKey(Template, on_delete=models.CASCADE, related_name='sections')
    name = models.CharField(max_length=255)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_template_sections')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_template_sections')

    class Meta:
        verbose_name = 'Template Section'
        verbose_name_plural = 'Template Sections'
        db_table = 'template_sections'
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['is_active']),
            models.Index(fields=['order']),
            models.Index(fields=['template', 'order']),
        ]
        ordering = ['order']

    def __str__(self):
        return f"{self.name} ({self.uuid})"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)

class TemplateLine(models.Model):
    """
    Represents a single line/row within a template section.
    Each line can contain multiple fields arranged horizontally.
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    section = models.ForeignKey(TemplateSection, on_delete=models.CASCADE, related_name='lines')
    label = models.CharField(max_length=255, blank=True, null=True)  # Optional line label/description
    order = models.IntegerField(default=0)  # Order within the section
    is_active = models.BooleanField(default=True)
    layout = models.CharField(
        max_length=50, 
        choices=[
            ('horizontal', 'Horizontal Layout'),
            ('vertical', 'Vertical Layout'),
            ('grid', 'Grid Layout')
        ],
        default='horizontal'
    )  # How fields are arranged in this line
    width_distribution = models.JSONField(default=list, blank=True)  # Width percentages for each field
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_template_lines')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_template_lines')

    class Meta:
        verbose_name = 'Template Line'
        verbose_name_plural = 'Template Lines'
        db_table = 'template_lines'
        indexes = [
            models.Index(fields=['section', 'order']),
            models.Index(fields=['is_active']),
            models.Index(fields=['order']),
        ]
        ordering = ['order']

    def __str__(self):
        label_part = f" - {self.label}" if self.label else ""
        return f"Line {self.order} in {self.section.name}{label_part} ({self.uuid})"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)

FIELD_TYPE_CHOICES = [
    ('text', 'Text Input'),
    ('textarea', 'Large Text Input'),
    ('number', 'Number Input'),
    ('email', 'Email Input'),
    ('date', 'Date Input'),
    ('select', 'Single Select Dropdown'),
    ('multiselect', 'Multi Select Dropdown'),
    ('radio', 'Radio Buttons'),
    ('checkbox', 'Checkbox'),
    ('custom', 'Custom Component'),  
]

CUSTOM_COMPONENT_CHOICES = [
    ('teeth_chart', 'Teeth Chart Selector'),
    ('anesthesia_list', 'Anesthesia from Inventory'),
    ('medication_list', 'Medication from Inventory'),
    ('diagnosis_codes', 'Diagnosis Codes'),
    ('procedure_codes', 'Procedure Codes'),
    ('nurses_list', 'Nurses List'),
]
    
class TemplateActionItem(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    line = models.ForeignKey(TemplateLine, on_delete=models.CASCADE, related_name='action_items')  # Changed from section to line
    label = models.CharField(max_length=255, blank=True, null=True)  # Label for the action item
    action_type = models.CharField(max_length=255, choices=FIELD_TYPE_CHOICES, default='text')
    action_options = models.JSONField(default=list, blank=True, null=True)
    action_component = models.CharField(max_length=255, choices=CUSTOM_COMPONENT_CHOICES, blank=True, null=True)
    is_other_option = models.BooleanField(default=False)
    other_option_text = models.CharField(max_length=255, blank=True, null=True)
    action_placeholder_text = models.CharField(max_length=255, blank=True, null=True)
    action_help_text = models.TextField(blank=True, null=True)
    action_default_value = models.TextField(blank=True, null=True)
    action_validation_rules = models.JSONField(default=dict, blank=True)  # For field validation
    is_required = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)  # Order within the line (left to right)
    width_percentage = models.PositiveIntegerField(default=25)  # Field width as percentage of line
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_template_section_fields')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_template_section_fields')

    class Meta:
        verbose_name = 'Template Action Item'
        verbose_name_plural = 'Template Action Items'
        db_table = 'template_action_items'
        indexes = [
            models.Index(fields=['action_type']),
            models.Index(fields=['order']),
            models.Index(fields=['is_active']),
            models.Index(fields=['line', 'order']),
        ]
        ordering = ['order']
    
    def __str__(self):
        label_display = self.label if self.label else f"{self.action_type} action"
        return f"{label_display} ({self.uuid})"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)
    
class TemplateUsage(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    template = models.ForeignKey(Template, on_delete=models.CASCADE, related_name='usages')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='template_usages')
    used_at = models.DateTimeField(auto_now_add=True)
    session_id = models.ForeignKey(UserSession, on_delete=models.CASCADE, related_name='template_usages')
    data = models.JSONField(default=dict, blank=True, null=True)

    class Meta:
        verbose_name = 'Template Usage'
        verbose_name_plural = 'Template Usages'
        db_table = 'template_usages'
        indexes = [
            models.Index(fields=['template']),
            models.Index(fields=['user']),
            models.Index(fields=['used_at']),
            models.Index(fields=['template', 'used_at']),
        ]
        # Removed unique_together to allow multiple usages

    def __str__(self):
        return f"Usage {self.uuid}"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)
        
        # Update template usage count
        if self._state.adding:  # Only on creation, not updates
            self.template.usage_count = self.template.usages.count()
            self.template.save(update_fields=['usage_count'])

class TemplateRating(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    template = models.ForeignKey(Template, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='template_ratings')
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_template_ratings')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_template_ratings')

    class Meta:
        verbose_name = 'Template Rating'
        verbose_name_plural = 'Template Ratings'
        db_table = 'template_ratings'
        indexes = [
            models.Index(fields=['template']),
            models.Index(fields=['user']),
            models.Index(fields=['rating']),
            models.Index(fields=['created_at']),
        ]
        unique_together = [['template', 'user']]

    def __str__(self):
        return f"Rating {self.rating} for {self.template.name} by {self.user.username}"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)
        
        # Update template average rating
        from django.db.models import Avg
        avg_rating = self.template.ratings.aggregate(avg=Avg('rating'))['avg']
        self.template.average_rating = round(avg_rating, 2) if avg_rating else 0.00
        self.template.save(update_fields=['average_rating'])

class TemplateLibrary(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='template_library')
    template = models.ForeignKey(Template, on_delete=models.CASCADE, related_name='library_entries')
    added_at = models.DateTimeField(auto_now_add=True)
    is_favorite = models.BooleanField(default=False)  # For marking favorites
    is_shared = models.BooleanField(default=False)  # For sharing templates with other users
    notes = models.TextField(blank=True, null=True)  # Personal notes about the template

    class Meta:
        verbose_name = 'Template Library'
        verbose_name_plural = 'Template Libraries'
        db_table = 'template_libraries'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['template']),
            models.Index(fields=['is_favorite']),
            models.Index(fields=['added_at']),
        ]
        unique_together = [['user', 'template']]

    def __str__(self):
        return f"{self.user.username}'s library - {self.template.name}"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)

# New model for template data collection (when templates are filled out)
class TemplateSubmission(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    template = models.ForeignKey(Template, on_delete=models.CASCADE, related_name='submissions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='template_submissions')
    submission_data = models.JSONField(default=dict) 
    patient_id = models.CharField(max_length=255, blank=True, null=True)  # ID for associating with patient records
    session_id = models.ForeignKey(UserSession, on_delete=models.CASCADE, related_name='template_submissions')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Template Submission'
        verbose_name_plural = 'Template Submissions'
        db_table = 'template_submissions'
        indexes = [
            models.Index(fields=['template']),
            models.Index(fields=['user']),
            models.Index(fields=['session_id']),
            models.Index(fields=['is_completed']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"Submission {self.uuid}"
    
    def save(self, *args, **kwargs):
        if not self.uuid:
            self.uuid = uuid.uuid4()
        super().save(*args, **kwargs)



# create object sample to create template
"""
 order = models.IntegerField(default=0)  # Order within the section
    is_active = models.BooleanField(default=True)
    layout = models.CharField(
        max_length=50, 
        choices=[
            ('horizontal', 'Horizontal Layout'),
            ('vertical', 'Vertical Layout'),
            ('grid', 'Grid Layout')
        ],
        default='horizontal'
    )  # How fields are arranged in this line
    width_distribution = models.JSONField(default=list, blank=True)  # Width percentages for each field
{
    "name": "Template 1",
    "description": "This is a template for a form",
    "sections": [
        {
            "name": "Section 1",
            "description": "This is a section for a form",
            "order": 1,
            "lines": [
                {
                    "label": "Your Name",
                    "description": "Enter your name",
                    "order": 1,
                    "is_active": true,
                    "layout": "horizontal",
                    "width_distribution": [25, 25, 25, 25],
                    "action_items": [
                        {
                            "action_type": "text",
                            "action_options": [],
                            "action_component": "",
                            "action_placeholder_text": "Enter your name",
                            "action_help_text": "This is a help text",
                            "action_default_value": "John Doe",
                            "action_validation_rules": {},
                            "is_required": true,
                            "order": 1,
                            "width_percentage": 25,
                        }
                    ]
                },
                {
                    "label": "Your Age",
                    "description": "Enter your age",
                    "order": 2,
                    "is_active": true,
                    "layout": "horizontal",
                    "width_distribution": [25, 25, 25, 25],
                    "action_items": [
                        {
                            "action_type": "number",
                            "action_options": [],
                            "action_component": "",
                            "action_placeholder_text": "Enter your age",
                            "action_help_text": "This is a help text",
                            "action_default_value": "25",
                            "action_validation_rules": {},
                            "is_required": true,
                            "order": 1,
                            "width_percentage": 25,
                        }
                    ]
                },
                {
                    "label": "Your Gender",
                    "description": "Select your gender",
                    "order": 3,
                    "is_active": true,
                    "layout": "horizontal",
                    "width_distribution": [25, 25, 25, 25],
                    "action_items": [
                        {
                            "action_type": "select",
                            "action_options": ["Male", "Female"],
                            "action_placeholder_text": "Select your gender",
                            "is_other_option": true,
                            "other_option_text": "Other",
                            "action_help_text": "This is a help text",
                            "action_default_value": "Male",
                            "action_validation_rules": {},
                            "is_required": true,
                            "order": 1,
                            "width_percentage": 25,
                        }
                    ]
                },
                {
                    "label": "Pain in which tooth",
                    "description": "Select the tooth that is in pain",
                    "order": 4,
                    "is_active": true,
                    "layout": "horizontal",
                    "width_distribution": [25, 25, 25, 25],
                    "action_items": [
                        {
                            "action_type": "custom",
                            "action_component": "teeth_chart",
                            "action_placeholder_text": "Select the tooth that is in pain",
                            "is_other_option": true,
                            "other_option_text": "Other",
                            "action_help_text": "This is a help text",
                            "action_default_value": "1",
                            "action_validation_rules": {},
                            "is_required": true,
                            "order": 1,
                            "width_percentage": 25,
                        },
                        {
                            "action_type": "custom",
                            "action_component": "anesthesia_list",
                            "action_placeholder_text": "Select the anesthesia",
                            "is_other_option": true,
                            "other_option_text": "Other",
                            "action_help_text": "This is a help text",
                            "action_default_value": "1",
                            "action_validation_rules": {},
                            "is_required": true,
                            "order": 2,
                            "width_percentage": 25,
                        }
                    ]
                }
            ]
        }
    ]
}
"""