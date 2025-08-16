from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, FileField, IntegerField, HiddenField, MultipleFileField, ValidationError
from wtforms.validators import DataRequired, Email, Length, URL, Optional, NumberRange
from flask_wtf.file import FileAllowed


class HomeContentForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired()])
    bio = TextAreaField('Bio', validators=[DataRequired()])
    
    resume_file = FileField('Resume File')
    profile_image = FileField('Profile Image')

    github_link = StringField('GitHub')
    linkedin_link = StringField('LinkedIn')
    facebook_link = StringField('Facebook')
    email_link = StringField('Email', validators=[Email()])

    experience_years = IntegerField('Years of Experience')
    projects_completed = IntegerField('Projects Completed')
    technologies_mastered = IntegerField('Technologies Mastered')
    hire_me_link = StringField('Hire Me Link (URL)', validators=[DataRequired()])

    submit = SubmitField('Update Content')


class RoleAddForm(FlaskForm):
    new_role = StringField('New Role', validators=[DataRequired()])
    submit = SubmitField('Add Role')

class RoleEditForm(FlaskForm):
    role_id = HiddenField(validators=[DataRequired()])
    role_text = StringField('Role Text', validators=[DataRequired()])
    submit = SubmitField('Update Role')

class RoleDeleteForm(FlaskForm):
    role_id = HiddenField(validators=[DataRequired()])
    submit = SubmitField('Delete')


class ExperienceForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[DataRequired()])
    from_date = StringField('From (mm/yyyy)', validators=[DataRequired(), Length(max=7)])
    to_date = StringField('To (mm/yyyy)', validators=[DataRequired(), Length(max=7)])
    location = StringField('Location', validators=[DataRequired(), Length(max=100)])
    domain_name = StringField('Domain Name', validators=[DataRequired(), Length(max=100)])
    company_name = StringField('Company Name', validators=[DataRequired(), Length(max=100)])
    bio = TextAreaField('Bio', validators=[DataRequired()])
    submit = SubmitField('Save')

class EducationForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[DataRequired()])
    from_date = StringField('From (mm/yyyy)', validators=[DataRequired(), Length(max=7)])
    to_date = StringField('To (mm/yyyy)', validators=[DataRequired(), Length(max=7)])
    location = StringField('Location', validators=[DataRequired(), Length(max=100)])
    institution_name = StringField('School/College/University', validators=[DataRequired(), Length(max=150)])
    submit = SubmitField('Save')
    
class SkillForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[DataRequired()])
    skill_name = StringField('Skill Name', validators=[DataRequired(), Length(max=100)])
    submit = SubmitField('Save')


class AboutMeForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[DataRequired()])
    name = StringField('Name', validators=[DataRequired()])
    total_experience = StringField('Total Experience', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired()])
    mobile = StringField('Mobile Number', validators=[DataRequired()])
    nationality = StringField('Nationality', validators=[DataRequired()])
    freelance = StringField('Freelance', validators=[DataRequired()])
    language = StringField('Language', validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired()])
    submit = SubmitField('Save')
    
class ServiceForm(FlaskForm):
    number = StringField('Number', validators=[DataRequired(), Length(max=10)])
    title = StringField('Title', validators=[DataRequired(), Length(max=255)])
    description = TextAreaField('Description', validators=[DataRequired()])
    link = StringField('Link', validators=[DataRequired(), URL(), Length(max=500)])
    submit = SubmitField('Submit')  
    
ALLOWED_EXTS = ["jpg", "jpeg", "png"]

class WorkForm(FlaskForm):
    # --- hidden primary‑key for “Edit” mode ---
    id = HiddenField()

    # --- core fields ---
    number        = IntegerField("Number",
                     validators=[DataRequired(), NumberRange(min=1)])
    title         = StringField("Title",
                     validators=[DataRequired(), Length(max=150)])
    name          = StringField("Name",
                     validators=[DataRequired(), Length(max=150)])
    description   = TextAreaField("Description",
                     validators=[DataRequired(), Length(max=1000)])
    technologies  = StringField("Technologies Used",
                     validators=[DataRequired(), Length(max=255)])

    # --- links (optional but must be valid URLs if provided) ---
    website_link  = StringField("Website Link",
                     validators=[Optional(), URL()])
    github_link   = StringField("GitHub Link",
                     validators=[Optional(), URL()])

    # --- multiple image uploads ---
    images        = MultipleFileField(
        "Images (3 - 10 JPEG/PNG)",
        validators=[FileAllowed(ALLOWED_EXTS, "JPEG/PNG only")]
    )

    submit        = SubmitField("Save")

    # -------- custom validation --------
    def validate_images(self, field):
        """
        • Require at least 3 and at most 10 images when *adding* a new record.
        • When *editing*, the user may leave this empty - handled in the route.
        """
        # Only enforce on NEW record (no id yet)
        is_new = not self.id.data

        # field.data is a list of FileStorage objects
        count = len([f for f in field.data if f and f.filename])

        if is_new and count == 0:
            raise ValidationError("Please upload 3-10 images.")
        if count and not (3 <= count <= 10):
            raise ValidationError("You must upload between 3 and 10 images.")  
    
ALLOWED_EXTENSIONS = ['jpg', 'jpeg', 'png']
class AchievementForm(FlaskForm):
    id = HiddenField()

    number = IntegerField("Number", validators=[DataRequired(), NumberRange(min=1)])
    title = StringField("Title", validators=[DataRequired(), Length(max=150)])
    name = StringField("Name", validators=[DataRequired(), Length(max=150)])
    description = TextAreaField("Description", validators=[DataRequired(), Length(max=1000)])
    link = StringField("Link", validators=[Optional(), URL()])
    
    images = MultipleFileField(
        "Upload Images (1 to 3)",
        validators=[FileAllowed(ALLOWED_EXTENSIONS, "Only .jpg, .jpeg, .png allowed")]
    )

    submit = SubmitField("Save")

    def validate_images(self, field):
        files = [f for f in field.data if f and f.filename]
        if not self.id.data and len(files) == 0:
            raise ValidationError("Please upload at least 1 image.")
        if len(files) > 3:
            raise ValidationError("You can upload a maximum of 3 images.")

class BlogForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(min=3, max=200)])
    content = TextAreaField('Content', validators=[DataRequired(), Length(min=10)])
    submit = SubmitField('Submit')
    
class ContactForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    subject = StringField('Subject', validators=[DataRequired()])
    message = TextAreaField('Message', validators=[DataRequired()])
    submit = SubmitField('Send Message')
    
ALLOWED_EXTENSIONS = ['jpg', 'jpeg', 'png']

class PurposeForm(FlaskForm):
    heading = StringField('Section Heading', validators=[
        DataRequired(),
        Length(max=255)
    ])
    
    image_inspire = FileField('Upload Inspire Image', validators=[
        FileAllowed(ALLOWED_EXTENSIONS, 'Only JPG, JPEG, PNG formats allowed.')
    ])
    
    image_lead = FileField('Upload Lead Image', validators=[
        FileAllowed(ALLOWED_EXTENSIONS, 'Only JPG, JPEG, PNG formats allowed.')
    ])
    
    image_impact = FileField('Upload Impact Image', validators=[
        FileAllowed(ALLOWED_EXTENSIONS, 'Only JPG, JPEG, PNG formats allowed.')
    ])
    
    submit = SubmitField('Update Section')
    
    
ALLOWED_EXTENSIONS = ["jpg", "jpeg", "png"]

class AlbumForm(FlaskForm):
    id        = HiddenField()        # blank for "Add", filled for "Edit"
    header    = StringField("Header",    validators=[DataRequired(), Length(max=255)])
    subheader = StringField("Subheader", validators=[DataRequired(), Length(max=255)])
    images    = MultipleFileField("Images (2-10 files)", 
                 validators=[FileAllowed(ALLOWED_EXTENSIONS, "Images only!")])
    submit    = SubmitField("Save")

    # ---- custom validation: 2–10 images on ADD ----
    def validate_images(self, field):
        files = [f for f in field.data if f and f.filename]
        is_new = not self.id.data            # id empty = adding
        if is_new and len(files) < 2:
            raise ValidationError("Please upload at least 2 images.")
        if len(files) > 10:
            raise ValidationError("You can upload a maximum of 10 images.")