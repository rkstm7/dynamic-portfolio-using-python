from flask import Flask,session, render_template, request, flash, session, redirect, url_for
import mysql.connector
# from mysql.connector import Error
from dotenv import load_dotenv
import os
from werkzeug.security import check_password_hash
from functools import wraps
from flask_wtf import FlaskForm, CSRFProtect
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, ValidationError, Email
from werkzeug.security import generate_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from flask_mail import Mail, Message
from oauthlib.oauth2 import WebApplicationClient
import requests
import re
from random import randint
from wtforms.validators import EqualTo
from flask_mail import Message

load_dotenv()

app = Flask(__name__)

app.secret_key = os.urandom(32)
csrf = CSRFProtect(app)
# Enable CSRF protection

@app.context_processor
def inject_admin_status():
    return {'admin_logged_in': session.get('admin_logged_in', False)}


def universal_email_validator(_, field):
    email = field.data.strip()

    #Allowed domain list
    allowed_domains = [
        'gmail.com', 'yahoo.com', 'outlook.com', 'bvucoep.edu.in',
        'gov.in', 'ac.in', 'edu.in', 'org.in'
    ]

    #Disposable (temporary) domains to block
    disposable_domains = [
        'tempmail.com', '10minutemail.com', 'mailinator.com',
        'guerrillamail.com', 'fakeinbox.com'
    ]

    #General email format regex
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        raise ValidationError('Enter a valid email address (e.g., johndoe@example.com).')

    #Extract username and domain
    try:
        username, domain_part = email.split('@')
    except ValueError:
        raise ValidationError('Invalid email structure.')

    domain_lower = domain_part.lower()

    #Check if domain is allowed
    if domain_lower not in allowed_domains:
        raise ValidationError(f'Only emails from {", ".join(allowed_domains)} are allowed.')

    #Check if domain is a known disposable
    if domain_lower in disposable_domains:
        raise ValidationError('Disposable email addresses are not allowed.')

    #Prevent like double dots or invalid parts
    if '..' in domain_lower or any(not part.isalnum() for part in domain_lower.split('.') if part):
        raise ValidationError('Email domain contains invalid characters or format.')

    #last segment
    tld = domain_lower.split('.')[-1]
    if not tld.isalpha() or len(tld) < 2:
        raise ValidationError('Email domain extension is invalid (e.g., .com, .org, .in).')

    #Prevent ".com", ".in", etc. in the username
    forbidden_exts = ['.com', '.in', '.org', '.net', '.edu']
    if any(ext in username for ext in forbidden_exts):
        raise ValidationError('Email username cannot contain domain-like extensions (e.g., .com, .in).')

    #Prevent usernames with consecutive special characters
    if '..' in username or '--' in username or '__' in username:
        raise ValidationError('Username cannot contain consecutive special characters.')

    #Prevent starting/ending with special characters
    if username[0] in '._-' or username[-1] in '._-':
        raise ValidationError('Username cannot start or end with special characters.')

    #Block usernames that are only digits
    if username.isdigit():
        raise ValidationError('Username cannot be numbers only.')

    #Length checks
    if len(email) > 254 or len(username) < 3:
        raise ValidationError('Email is too long or username is too short.')


        
class SimpleLoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")
    
class SimpleRegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), universal_email_validator])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Register")



def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function



# Razorpay Setup
import razorpay
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_SECRET = os.getenv("RAZORPAY_SECRET")

# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_SECRET))

# ===================== Razorpay Payment =====================

@app.route("/buy")
def buy_website():
    return render_template("purchase.html")  # Page with "Buy Now" button

@app.route("/pay-razorpay", methods=["POST"])
def pay_razorpay():
    order_amount = 210000  # ₹2100 in paise
    order_currency = 'INR'
    order_receipt = 'order_rcpt_portfolio'

    order = razorpay_client.order.create({
        'amount': order_amount,
        'currency': order_currency,
        'receipt': order_receipt,
        'payment_capture': '1'
    })

    return render_template("razorpay_checkout.html", order=order, key_id=RAZORPAY_KEY_ID)

# ===================== Profile Page =====================

@app.route('/')
def home():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Homepage content
    cursor.execute("SELECT * FROM homepage_content WHERE id = 1")
    homepage = cursor.fetchone()

    # Dynamic roles
    cursor.execute("SELECT role_text FROM roles WHERE homepage_id = 1")
    roles_data = cursor.fetchall()

    # Purpose section (optional: default id = 1)
    cursor.execute("SELECT * FROM purpose_section WHERE id = 1")
    purpose = cursor.fetchone()

    cursor.close()
    conn.close()

    roles = [role['role_text'] for role in roles_data]
    name = homepage.get('full_name', 'Your Name')
    bio = homepage.get('bio', '')
    resume_file = homepage.get('resume_file', '')
    profile_image = homepage.get('profile_image', '')

    social_links = {
        'github': homepage.get('github_link', ''),
        'linkedin': homepage.get('linkedin_link', ''),
        'facebook': homepage.get('facebook_link', ''),
        'email': homepage.get('email_link', '')
    }

    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM albums ORDER BY id DESC")
    rows = cur.fetchall()
    for r in rows:
        r["image_list"] = r["images"].split(",") if r["images"] else []
    cur.close()
    conn.close()
    
    
    return render_template(
        'index.html',
        roles=roles,
        name=name,
        bio=bio,
        resume_file=resume_file,
        profile_image=profile_image,
        social_links=social_links,
        experience_years=homepage.get('experience_years', 0),
        projects_completed=homepage.get('projects_completed', 0),
        technologies_mastered=homepage.get('technologies_mastered', 0),
        hire_me_link=homepage.get('hire_me_link', '#'),
        purpose=purpose,
        albums=rows
    )


#Experience Route here
@app.route('/experience')
def experience():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM experiences ORDER BY from_year DESC")
    experiences = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template('experience.html', experiences=experiences)



# =============================
#      ADMIN HOME MANAGER
# =============================

from flask import flash
import os
from werkzeug.utils import secure_filename
from flask import current_app  # for dynamic path resolution
from forms import HomeContentForm, RoleAddForm, RoleEditForm, RoleDeleteForm,ExperienceForm
@app.route('/admin/manage-home', methods=['GET', 'POST'])
@admin_required
def manage_home():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM homepage_content WHERE id = 1")
    content = cursor.fetchone()

    cursor.execute("SELECT * FROM roles WHERE homepage_id = 1")
    roles = cursor.fetchall()
    cursor.close()
    conn.close()

    form = HomeContentForm()
    add_form = RoleAddForm()

    roles_forms = []
    for role in roles:
        edit_form = RoleEditForm(role_id=role['id'], role_text=role['role_text'])
        delete_form = RoleDeleteForm(role_id=role['id'])
        roles_forms.append((role, edit_form, delete_form))

    if request.method == 'POST' and form.validate_on_submit():
        # 🟡 Do not assume it's always uploaded; check if it's a file
        resume_file = form.resume_file.data
        profile_image = form.profile_image.data

        resume_filename = content['resume_file']
        profile_filename = content['profile_image']

        if resume_file and hasattr(resume_file, 'filename') and resume_file.filename != '':
            secure_resume = secure_filename(resume_file.filename)
            resume_path = os.path.join(current_app.static_folder, 'uploads', secure_resume)
            resume_file.save(resume_path)
            resume_filename = secure_resume

        if profile_image and hasattr(profile_image, 'filename') and profile_image.filename != '':
            secure_image = secure_filename(profile_image.filename)
            image_path = os.path.join(current_app.static_folder, 'uploads', secure_image)
            profile_image.save(image_path)
            profile_filename = secure_image

        # Update DB
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
    UPDATE homepage_content
    SET full_name=%s, bio=%s, resume_file=%s, profile_image=%s,
        github_link=%s, linkedin_link=%s, facebook_link=%s, email_link=%s,
        experience_years=%s, projects_completed=%s, technologies_mastered=%s, hire_me_link=%s
    WHERE id=1
""", (
    form.full_name.data,
    form.bio.data,
    resume_filename,
    profile_filename,
    form.github_link.data,
    form.linkedin_link.data,
    form.facebook_link.data,
    form.email_link.data,
    form.experience_years.data,
    form.projects_completed.data,
    form.technologies_mastered.data,
    form.hire_me_link.data
))
        conn.commit()
        cursor.close()
        conn.close()

        flash("Homepage content updated successfully!", "success")
        return redirect(url_for('manage_home'))

    elif request.method == 'GET':
        # Only populate form data on GET
        form.full_name.data = content['full_name']
        form.bio.data = content['bio']
        form.github_link.data = content['github_link']
        form.linkedin_link.data = content['linkedin_link']
        form.facebook_link.data = content['facebook_link']
        form.email_link.data = content['email_link']
        form.experience_years.data = content['experience_years']
        form.projects_completed.data = content['projects_completed']
        form.technologies_mastered.data = content['technologies_mastered']
        form.hire_me_link.data = content['hire_me_link']


    return render_template(
        'admin/admin_manage_profile.html',
        form=form,
        add_form=add_form,
        roles_forms=roles_forms,
        content=content
    )

    
# Add Role
@app.route('/admin/add-role', methods=['POST'])
@admin_required
def add_role():
    form = RoleAddForm()
    if form.validate_on_submit():
        role = form.new_role.data
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO roles (homepage_id, role_text) VALUES (%s, %s)", (1, role))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Role added successfully!", "success")
    else:
        flash("Failed to add role. Invalid form data.", "danger")
    return redirect(url_for('manage_home'))

# Edit/Update Role
@app.route('/admin/edit-role/<int:role_id>', methods=['POST'])
@admin_required
def edit_role(role_id):
    form = RoleEditForm()
    if form.validate_on_submit():
        new_text = form.role_text.data
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE roles SET role_text=%s WHERE id=%s", (new_text, role_id))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Role updated successfully!", "success")
    else:
        flash("Failed to update role. Invalid form data.", "danger")
    return redirect(url_for('manage_home'))

# Delete Role
@app.route('/admin/delete-role/<int:role_id>', methods=['POST'])
@admin_required
def delete_role(role_id):
    form = RoleDeleteForm()
    if form.validate_on_submit():
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM roles WHERE id=%s", (role_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Role deleted successfully!", "success")
    else:
        flash("Failed to delete role. Invalid form data.", "danger")
    return redirect(url_for('manage_home'))



# ---------- View All Experiences in Admin Panel ----------
from forms import ExperienceForm
@app.route('/admin/experience')
def manage_experience():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM experience ORDER BY from_date DESC")
    experiences = cursor.fetchall()

    cursor.execute("SELECT title, description FROM resume_sections WHERE section='experience'")
    section = cursor.fetchone()  # title and description for the section

    cursor.close()
    db.close()

    return render_template('admin/manage_experience.html', experiences=experiences, section=section)


# ---------- Add New Experience ----------
@app.route('/admin/experience/add', methods=['GET', 'POST'])
@admin_required
def add_experience():
    form = ExperienceForm()
    if form.validate_on_submit():
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO experience (title, description, from_date, to_date, location, domain_name, company_name, bio)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            form.title.data, form.description.data,
            form.from_date.data, form.to_date.data,
            form.location.data, form.domain_name.data,
            form.company_name.data, form.bio.data
        ))
        db.commit()
        cursor.close()
        db.close()
        flash('Experience added successfully!', 'success')
        return redirect(url_for('manage_experience'))
    return render_template('admin/add_edit_experience.html', form=form, action='Add')


# ---------- Edit Existing Experience ----------
@app.route('/admin/experience/edit/<int:exp_id>', methods=['GET', 'POST'])
@admin_required
def edit_experience(exp_id):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM experience WHERE id = %s", (exp_id,))
    experience = cursor.fetchone()

    if not experience:
        flash("Experience not found.", "danger")
        return redirect(url_for('manage_experience'))

    form = ExperienceForm(data=experience)

    if form.validate_on_submit():
        cursor.execute("""
            UPDATE experience SET
                title=%s, description=%s, from_date=%s, to_date=%s,
                location=%s, domain_name=%s, company_name=%s, bio=%s
            WHERE id=%s
        """, (
            form.title.data, form.description.data,
            form.from_date.data, form.to_date.data,
            form.location.data, form.domain_name.data,
            form.company_name.data, form.bio.data, exp_id
        ))
        db.commit()
        flash("Experience updated successfully!", "success")
        return redirect(url_for('manage_experience'))

    cursor.close()
    db.close()
    return render_template('admin/add_edit_experience.html', form=form, action='Edit')


# ---------- Delete Experience ----------
@app.route('/admin/experience/delete/<int:exp_id>', methods=['POST'])
@admin_required
def delete_experience(exp_id):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("DELETE FROM experience WHERE id = %s", (exp_id,))
    db.commit()
    cursor.close()
    db.close()
    flash('Experience deleted successfully.', 'success')
    return redirect(url_for('manage_experience'))

#manage Experience
from forms import EducationForm

# ---------- View All Education Entries ----------
@app.route('/admin/education')
@admin_required
def manage_education():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM education ORDER BY from_date DESC")
    education_list = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template('admin/manage_education.html', education_list=education_list)


# ---------- Add Education ----------
@app.route('/admin/education/add', methods=['GET', 'POST'])
@admin_required
def add_education():
    form = EducationForm()
    if form.validate_on_submit():
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO education (title, description, from_date, to_date, location, institution_name)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            form.title.data, form.description.data,
            form.from_date.data, form.to_date.data,
            form.location.data, form.institution_name.data
        ))
        db.commit()
        cursor.close()
        db.close()
        flash('Education entry added successfully!', 'success')
        return redirect(url_for('manage_education'))
    return render_template('admin/add_edit_education.html', form=form, action='Add')


# ---------- Edit Education ----------
@app.route('/admin/education/edit/<int:edu_id>', methods=['GET', 'POST'])
@admin_required
def edit_education(edu_id):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM education WHERE id = %s", (edu_id,))
    education = cursor.fetchone()

    if not education:
        flash("Education entry not found.", "danger")
        return redirect(url_for('manage_education'))

    form = EducationForm(data=education)

    if form.validate_on_submit():
        cursor.execute("""
            UPDATE education SET
                title=%s, description=%s, from_date=%s, to_date=%s,
                location=%s, institution_name=%s
            WHERE id=%s
        """, (
            form.title.data, form.description.data,
            form.from_date.data, form.to_date.data,
            form.location.data, form.institution_name.data, edu_id
        ))
        db.commit()
        flash("Education updated successfully!", "success")
        return redirect(url_for('manage_education'))

    cursor.close()
    db.close()
    return render_template('admin/add_edit_education.html', form=form, action='Edit')


# ---------- Delete Education ----------
@app.route('/admin/education/delete/<int:edu_id>', methods=['POST'])
@admin_required
def delete_education(edu_id):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("DELETE FROM education WHERE id = %s", (edu_id,))
    db.commit()
    cursor.close()
    db.close()
    flash('Education entry deleted successfully.', 'success')
    return redirect(url_for('manage_education'))


#manage Resume
from forms import SkillForm

# ---------- View All Skills ----------
@app.route('/admin/skills')
@admin_required
def manage_skills():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM skills ORDER BY created_at DESC")
    skills = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template('admin/manage_skills.html', skills=skills)


# ---------- Add Skill ----------
@app.route('/admin/skills/add', methods=['GET', 'POST'])
@admin_required
def add_skill():
    form = SkillForm()
    if form.validate_on_submit():
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO skills (title, description, skill_name)
            VALUES (%s, %s, %s)
        """, (
            form.title.data, form.description.data, form.skill_name.data
        ))
        db.commit()
        cursor.close()
        db.close()
        flash('Skill added successfully!', 'success')
        return redirect(url_for('manage_skills'))
    return render_template('admin/add_edit_skill.html', form=form, action='Add')


# ---------- Edit Skill ----------
@app.route('/admin/skills/edit/<int:skill_id>', methods=['GET', 'POST'])
@admin_required
def edit_skill(skill_id):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM skills WHERE id = %s", (skill_id,))
    skill = cursor.fetchone()

    if not skill:
        flash("Skill not found.", "danger")
        return redirect(url_for('manage_skills'))

    form = SkillForm(data=skill)

    if form.validate_on_submit():
        cursor.execute("""
            UPDATE skills SET title=%s, description=%s, skill_name=%s WHERE id=%s
        """, (
            form.title.data, form.description.data, form.skill_name.data, skill_id
        ))
        db.commit()
        flash("Skill updated successfully!", "success")
        return redirect(url_for('manage_skills'))

    cursor.close()
    db.close()
    return render_template('admin/add_edit_skill.html', form=form, action='Edit')


# ---------- Delete Skill ----------
@app.route('/admin/skills/delete/<int:skill_id>', methods=['POST'])
@admin_required
def delete_skill(skill_id):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("DELETE FROM skills WHERE id = %s", (skill_id,))
    db.commit()
    cursor.close()
    db.close()
    flash('Skill deleted successfully.', 'success')
    return redirect(url_for('manage_skills'))


from forms import AboutMeForm

# ---------- Manage About Me ----------
@app.route('/admin/about-me', methods=['GET', 'POST'])
@admin_required
def manage_about_me():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM about_me ORDER BY id DESC LIMIT 1")
    about = cursor.fetchone()

    form = AboutMeForm(data=about)

    if form.validate_on_submit():
        if about:
            # Update existing record
            cursor.execute("""
                UPDATE about_me SET
                    title=%s, description=%s, name=%s, total_experience=%s,
                    email=%s, mobile=%s, nationality=%s, freelance=%s,
                    language=%s, location=%s
                WHERE id=%s
            """, (
                form.title.data, form.description.data, form.name.data,
                form.total_experience.data, form.email.data, form.mobile.data,
                form.nationality.data, form.freelance.data, form.language.data,
                form.location.data, about['id']
            ))
            flash("About Me updated successfully!", "success")
        else:
            # Insert new record
            cursor.execute("""
                INSERT INTO about_me (title, description, name, total_experience, email,
                    mobile, nationality, freelance, language, location)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                form.title.data, form.description.data, form.name.data,
                form.total_experience.data, form.email.data, form.mobile.data,
                form.nationality.data, form.freelance.data, form.language.data,
                form.location.data
            ))
            flash("About Me created successfully!", "success")

        db.commit()
        cursor.close()
        db.close()
        return redirect(url_for('manage_about_me'))

    cursor.close()
    db.close()
    return render_template('admin/manage_about_me.html', form=form)



#manage service
@app.route('/service')
def service():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM services")
    services = cursor.fetchall()
    return render_template('service.html', services=services)


from forms import ContactForm
from flask_mail import Mail, Message
import os
from dotenv import load_dotenv

load_dotenv()

app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT'))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_USERNAME')

mail = Mail(app)

#Connection settings
def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='',
        database='portfolio_db'
    )

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        # Save to DB
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO contact_messages (name, email, subject, message)
            VALUES (%s, %s, %s, %s)
        """
        data = (form.name.data, form.email.data, form.subject.data, form.message.data)
        cursor.execute(query, data)
        conn.commit()
        cursor.close()
        conn.close()

        # Send Email to Admin
        msg = Message(
            subject=f"New Contact Message: {form.subject.data}",
            recipients=[os.getenv('ADMIN_EMAIL')],
            body=f"""
You have received a new contact message.

Name: {form.name.data}
Email: {form.email.data}
Subject: {form.subject.data}

Message:
{form.message.data}
            """
        )
        mail.send(msg)

        flash('Your message has been sent successfully!', 'success')
        return redirect(url_for('contact'))

    return render_template('contact.html', form=form)

# Admin view of all contact messages
@app.route('/admin/manage-contact')
def manage_contact():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM contact_messages ORDER BY submitted_at DESC")
    messages = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/manage_contact.html', messages=messages)

# POST-only route to delete a contact message
@app.route('/admin/contact/delete/<int:message_id>', methods=['POST'])
def delete_contact(message_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM contact_messages WHERE id = %s", (message_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Message deleted successfully!', 'success')
    return redirect(url_for('manage_contact'))



@app.route('/resume')
def resume():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM experience ORDER BY from_date DESC")
    experiences = cursor.fetchall()

    cursor.execute("SELECT * FROM education ORDER BY from_date DESC")
    education_list = cursor.fetchall()

    cursor.execute("SELECT * FROM skills ORDER BY created_at DESC")
    skills = cursor.fetchall()

    cursor.execute("SELECT * FROM about_me ORDER BY id DESC LIMIT 1")
    about = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template('resume.html',
                           experiences=experiences,
                           education_list=education_list,
                           skills=skills,
                           about=about)




# Admin register
# Store OTPs temporarily
otp_store = {}

class OTPForm(FlaskForm):
    otp = StringField("OTP", validators=[DataRequired()])
    submit = SubmitField("Verify OTP")

@app.route('/admin/admin_register', methods=['GET', 'POST'])
def register():
    class SimpleRegisterFormWithConfirm(SimpleRegisterForm):
        confirm_password = PasswordField("Confirm Password", validators=[
            DataRequired(),
            EqualTo('password', message='Password do not match, please try again.')
        ])

    form = SimpleRegisterFormWithConfirm()

    if form.validate_on_submit():
        username = form.username.data
        email = form.email.data
        password = form.password.data
        confirm_password = form.confirm_password.data
        
        # checking pasword with confirm password matches
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('admin/admin_register.html', form=form)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admin WHERE username=%s OR email=%s", (username, email))
        existing_user = cursor.fetchone()
        cursor.close()
        conn.close()

        if existing_user:
            flash('Username or email already exists!', 'danger')
            return render_template('admin/admin_register.html', form=form)

        # Generate OTP and send email
        otp = str(randint(100000, 999999))
        otp_store[email] = {
            "otp": otp,
            "username": username,
            "password": password
        }
        disclaimer = (
            "\n\n---\n"
            "Disclaimer: This OTP is confidential and intended only for the registration process on the portfolio website. "
            "Do not share this OTP with anyone. If you did not request this registration, please ignore this email."
        )
        msg = Message('Your OTP for Admin Registration',
                  sender=app.config['MAIL_USERNAME'],
                  recipients=[email])
        msg.body = f'Your OTP for registration is: {otp}{disclaimer}'
        mail.send(msg)
        session['pending_email'] = email
        flash('An OTP has been sent to your email. Please verify to complete registration.', 'info')
        return redirect(url_for('verify_otp'))

    return render_template('admin/admin_register.html', form=form)

@app.route('/admin/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    form = OTPForm()
    email = session.get('pending_email')
    if not email or email not in otp_store:
        flash('No registration in progress or OTP expired.', 'danger')
        return redirect(url_for('register'))

    if form.validate_on_submit():
        entered_otp = form.otp.data
        stored_otp = otp_store[email]['otp']
        if entered_otp == stored_otp:
            username = otp_store[email]['username']
            password = otp_store[email]['password']
            hashed_password = generate_password_hash(password)
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO admin (username, email, password_hash) VALUES (%s, %s, %s)", (username, email, hashed_password))
            conn.commit()
            cursor.close()
            conn.close()
            otp_store.pop(email)
            session.pop('pending_email', None)
            flash('Admin registered successfully! You can now log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')
            return render_template('admin/verify_otp.html', form=form)
    return render_template('admin/verify_otp.html', form=form)

# Google OAuth config
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"

# --- Allow OAuthlib to use HTTP for local development only if running locally ---
if os.getenv("FLASK_ENV") == "development":
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

# Validate credentials
if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    raise RuntimeError("Google OAuth credentials are not set in environment variables.")

# OAuth client
client = WebApplicationClient(GOOGLE_CLIENT_ID)

def get_google_provider_cfg():
    return requests.get(GOOGLE_DISCOVERY_URL).json()

@app.route("/google_login")
def google_login():
    google_provider_cfg = get_google_provider_cfg()
    authorization_endpoint = google_provider_cfg["authorization_endpoint"]

    request_uri = client.prepare_request_uri(
        authorization_endpoint,
        redirect_uri=url_for("google_callback", _external=True),
        scope=["openid", "email", "profile"],
    )
    session["oauth_state"] = client.state
    return redirect(request_uri)

@app.route("/google_login/callback")
def google_callback():
    # Check CSRF state
    if request.args.get("state") != session.get("oauth_state"):
        flash("Invalid OAuth state parameter.", "danger")
        return redirect(url_for("login"))

    code = request.args.get("code")
    google_provider_cfg = get_google_provider_cfg()
    token_endpoint = google_provider_cfg["token_endpoint"]

    token_url, headers, body = client.prepare_token_request(
        token_endpoint,
        authorization_response=request.url,
        redirect_url=url_for("google_callback", _external=True),
        code=code
    )
    # Add client_id and client_secret to the body for Google's OAuth2 token endpoint
    body += f"&client_id={GOOGLE_CLIENT_ID}&client_secret={GOOGLE_CLIENT_SECRET}"
    token_response = requests.post(
        token_url,
        headers=headers,
        data=body,
    )

    client.parse_request_body_response(token_response.text)

    # Get user info
    userinfo_endpoint = google_provider_cfg["userinfo_endpoint"]
    uri, headers, body = client.add_token(userinfo_endpoint)
    userinfo_response = requests.get(uri, headers=headers, data=body)

    if userinfo_response.json().get("email_verified"):
        unique_id = userinfo_response.json()["sub"]
        users_email = userinfo_response.json()["email"]
        users_name = userinfo_response.json()["name"]

        # Check if user exists
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admin WHERE email = %s", (users_email,))
        user = cursor.fetchone()

        # Register new user if not exists
        if not user:
            cursor.execute(
                "INSERT INTO admin (username, email, password_hash) VALUES (%s, %s, %s)",
                (users_name, users_email, generate_password_hash("oauth_user_" + unique_id))
            )
            conn.commit()

        cursor.close()
        conn.close()

        # Start session
        session["admin"] = users_name
        session["admin_logged_in"] = True
        flash("Logged in with Google successfully!", "success")
        return redirect(url_for("dashboard"))

    else:
        flash("User email not verified by Google.", "danger")
        return redirect(url_for("login"))

@app.before_request
def check_admin_session():
    admin_routes = [
        '/admin/dashboard', '/admin/services', '/admin/services/add',
        '/admin/services/edit', '/admin/services/delete',
        '/admin/work', '/admin/work/add', '/admin/work/edit', '/admin/work/delete',
        '/admin/resume', '/admin/resume/add', '/admin/resume/edit', '/admin/resume/delete'
    ]
    if any(request.path.startswith(route) for route in admin_routes):
        if not session.get('admin'):
            return redirect(url_for('login'))

# Admin login
@app.route('/admin/admin_login', methods=['GET', 'POST'])
def login():
    form = SimpleLoginForm()
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admin WHERE username=%s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['admin'] = user['username']
            session['admin_logged_in'] = True
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    return render_template('admin/admin_login.html', form=form)

# --- Forget Password Functionality ---

# Configure Flask-Mail (add these to your .env and load them)
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
mail = Mail(app)

# Serializer for generating tokens
s = URLSafeTimedSerializer(app.secret_key)

class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    submit = SubmitField("Send Reset Link")

class ResetPasswordForm(FlaskForm):
    password = PasswordField("New Password", validators=[DataRequired()])
    submit = SubmitField("Reset Password")

@app.route('/admin/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admin WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if user:
            token = s.dumps(email, salt='password-reset-salt')
            reset_url = url_for('reset_password', token=token, _external=True)
            msg = Message('Password Reset Request',
                          sender=app.config['MAIL_USERNAME'],
                          recipients=[email])
            msg.body = f'Click the link to reset your password: {reset_url}'
            mail.send(msg)
            flash('A password reset link has been sent to your email.', 'info')
        else:
            flash('Email not found.', 'danger')
    return render_template('admin/forgot_password.html', form=form)

@app.route('/admin/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    form = ResetPasswordForm()
    try:
        email = s.loads(token, salt='password-reset-salt', max_age=3600)
    except (SignatureExpired, BadSignature):
        flash('The password reset link is invalid or has expired.', 'danger')
        return redirect(url_for('login'))

    if form.validate_on_submit():
        new_password = form.password.data
        hashed_password = generate_password_hash(new_password)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE admin SET password_hash=%s WHERE email=%s", (hashed_password, email))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Your password has been reset. Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('admin/reset_password.html', form=form)

@app.route('/admin/logout')
def logout():
    session.pop('admin', None)
    session.pop('admin_logged_in', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/admin/dashboard')
@admin_required
def dashboard():
    return render_template('admin/dashboard.html')

from forms import ServiceForm
@app.route('/services')
def show_services():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM services ORDER BY number ASC")
    services = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('service.html', services=services)


@app.route('/admin/services', methods=['GET'])
def manage_services():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM services ORDER BY id DESC")
    services = cursor.fetchall()
    cursor.close()
    conn.close()

    form = ServiceForm()
    return render_template('admin/manage_service.html', services=services, form=form)

@app.route('/admin/services/add', methods=['POST'])
def add_service():
    form = ServiceForm()
    if form.validate_on_submit():
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO services (number, title, description, link) VALUES (%s, %s, %s, %s)",
                       (form.number.data, form.title.data, form.description.data, form.link.data))
        conn.commit()
        cursor.close()
        conn.close()
    return redirect(url_for('manage_services'))

@app.route('/admin/services/edit/<int:id>', methods=['POST'])
def edit_service(id):
    form = ServiceForm()
    if form.validate_on_submit():
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE services SET number=%s, title=%s, description=%s, link=%s WHERE id=%s",
                       (form.number.data, form.title.data, form.description.data, form.link.data, id))
        conn.commit()
        cursor.close()
        conn.close()
    return redirect(url_for('manage_services'))

@app.route('/admin/services/delete/<int:id>', methods=['POST'])
def delete_service(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM services WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('manage_services'))



@app.route('/work')
def work():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM works ORDER BY number ASC")
    works = cursor.fetchall()
    for work in works:
        work['images'] = work['images'].split(',') if work['images'] else []
    cursor.close()
    conn.close()
    return render_template('work.html', works=works)


from forms import WorkForm
import uuid
from uuid import uuid4

UPLOAD_FOLDER = 'static/uploads'

# ------------------ ADD + EDIT + LIST ------------------
@app.route('/admin/manage-work', methods=['GET', 'POST'])
def manage_work():
    form = WorkForm()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    work_id = request.args.get('id', type=int)
    is_edit = bool(work_id)

    # ---------- 1. Populate form in EDIT mode ----------
    if request.method == 'GET' and is_edit:
        cursor.execute("SELECT * FROM works WHERE id=%s", (work_id,))
        work = cursor.fetchone()
        if not work:
            flash("Work entry not found.", "warning")
            return redirect(url_for('manage_work'))

        # Pre‑fill form fields
        form.id.data           = work['id']
        form.number.data       = work['number']
        form.title.data        = work['title']
        form.name.data         = work['name']
        form.description.data  = work['description']
        form.technologies.data = work['technologies']
        form.website_link.data = work['website_link']
        form.github_link.data  = work['github_link']

    # ---------- 2. Handle ADD or EDIT submission ----------
    if form.validate_on_submit():
        # gather / save uploaded files
        filenames = []
        uploaded_files = form.images.data     # MultipleFileField list

        if uploaded_files:
            for file in uploaded_files:
                if file and file.filename:
                    ext = file.filename.rsplit('.', 1)[-1].lower()
                    new_name = f"{uuid4().hex}.{ext}"
                    path = os.path.join(UPLOAD_FOLDER, new_name)
                    file.save(path)
                    filenames.append(new_name)

        if is_edit:
            # keep current images if none uploaded
            if not filenames:
                cursor.execute("SELECT images FROM works WHERE id=%s", (work_id,))
                current = cursor.fetchone()
                filenames = current['images'].split(',') if current and current['images'] else []

            cursor.execute("""
                UPDATE works SET number=%s, title=%s, name=%s, description=%s,
                    technologies=%s, website_link=%s, github_link=%s, images=%s
                WHERE id=%s
            """, (
                form.number.data, form.title.data, form.name.data,
                form.description.data, form.technologies.data,
                form.website_link.data, form.github_link.data,
                ','.join(filenames), work_id
            ))
            flash("Work updated successfully.", "success")
        else:
            cursor.execute("""
                INSERT INTO works (number, title, name, description,
                    technologies, website_link, github_link, images)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                form.number.data, form.title.data, form.name.data,
                form.description.data, form.technologies.data,
                form.website_link.data, form.github_link.data,
                ','.join(filenames)
            ))
            flash("New work/project added successfully.", "success")

        conn.commit()
        return redirect(url_for('manage_work'))

    # ---------- 3. Fetch list for table ----------
    cursor.execute("SELECT * FROM works ORDER BY number ASC")
    works = cursor.fetchall()
    for w in works:
        w['images'] = w['images'].split(',') if w['images'] else []

    cursor.close()
    conn.close()
    return render_template('admin/manage_work.html', form=form, works=works)

# ------------------ DELETE ------------------
@app.route('/admin/work/delete/<int:id>', methods=['POST'])
def delete_work(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT images FROM works WHERE id=%s", (id,))
    work = cursor.fetchone()
    if work and work['images']:
        for fname in work['images'].split(','):
            path = os.path.join(UPLOAD_FOLDER, fname)
            if os.path.exists(path):
                os.remove(path)

    cursor.execute("DELETE FROM works WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()

    flash("Work deleted.", "success")
    return redirect(url_for('manage_work'))


@app.route('/admin/resume')
@admin_required
def manage_resume():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM resume")
    resume_items = cursor.fetchall()
    return render_template('admin/resume.html', resume=resume_items)


@app.route('/admin/resume/add', methods=['POST'])
@admin_required
def add_resume():
    section = request.form['section']
    title = request.form['title']
    description = request.form['description']
    period = request.form['period']
    source = request.form['source']

    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("INSERT INTO resume (section, title, description, period, source) VALUES (%s, %s, %s, %s, %s)",
                   (section, title, description, period, source))
    db.commit()
    cursor.close()
    db.close()
    return redirect(url_for('manage_resume'))


@app.route('/admin/resume/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_resume(id):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':
        section = request.form['section']
        title = request.form['title']
        description = request.form['description']
        period = request.form['period']
        source = request.form['source']

        cursor.execute("""
            UPDATE resume 
            SET section=%s, title=%s, description=%s, period=%s, source=%s 
            WHERE id=%s
        """, (section, title, description, period, source, id))
        db.commit()
        cursor.close()
        db.close()
        return redirect(url_for('manage_resume'))

    # GET request
    cursor.execute("SELECT * FROM resume WHERE id=%s", (id,))
    resume_item = cursor.fetchone()
    cursor.close()
    db.close()
    return render_template('admin/edit_resume.html', resume=resume_item)



@app.route('/admin/resume/delete/<int:id>')
@admin_required
def delete_resume(id):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("DELETE FROM resume WHERE id=%s", (id,))
    db.commit()
    cursor.close()
    db.close()
    return redirect(url_for('manage_resume'))



@app.route('/achievements')
def achievements():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM achievements ORDER BY number ASC")
    achievements = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('achievements.html', achievements=achievements)


from forms import AchievementForm
UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}

@app.route('/admin/manage-achievement', methods=['GET', 'POST'])
def manage_achievement():
    form = AchievementForm()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST' and form.validate_on_submit():
        images = request.files.getlist('images')
        id = form.id.data

        saved_filenames = []
        for image in images:
            if image and image.filename != '':
                ext = image.filename.rsplit('.', 1)[-1].lower()
                if ext in ALLOWED_EXTENSIONS:
                    unique_name = f"{uuid.uuid4().hex}.{ext}"
                    image_path = os.path.join(UPLOAD_FOLDER, unique_name)
                    image.save(image_path)
                    saved_filenames.append(unique_name)

        image_string = ",".join(saved_filenames) if saved_filenames else None

        # Update case
        if id:
            cursor.execute("SELECT images FROM achievements WHERE id=%s", (id,))
            old = cursor.fetchone()
            old_images = old['images'].split(',') if old and old['images'] else []

            # Delete old images if new ones uploaded
            if saved_filenames:
                for img in old_images:
                    try:
                        os.remove(os.path.join(UPLOAD_FOLDER, img))
                    except Exception:
                        pass

                cursor.execute("""
                    UPDATE achievements
                    SET number=%s, title=%s, name=%s, description=%s, link=%s, images=%s
                    WHERE id=%s
                """, (
                    form.number.data, form.title.data, form.name.data,
                    form.description.data, form.link.data, image_string, id
                ))
            else:
                cursor.execute("""
                    UPDATE achievements
                    SET number=%s, title=%s, name=%s, description=%s, link=%s
                    WHERE id=%s
                """, (
                    form.number.data, form.title.data, form.name.data,
                    form.description.data, form.link.data, id
                ))

            flash("Achievement updated successfully.", "success")
        else:
            if not saved_filenames:
                flash("At least one image is required.", "danger")
                return redirect(url_for('manage_achievement'))

            cursor.execute("""
                INSERT INTO achievements (number, title, name, description, link, images)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                form.number.data, form.title.data, form.name.data,
                form.description.data, form.link.data, image_string
            ))
            flash("Achievement added successfully.", "success")

        conn.commit()
        return redirect(url_for('manage_achievement'))

    # GET request: show form and table
    cursor.execute("SELECT * FROM achievements ORDER BY number ASC")
    achievements = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template("admin/manage_achievement.html", form=form, achievements=achievements)


@app.route('/admin/achievement/delete/<int:id>', methods=['POST'])
def delete_achievement(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Delete images from disk
    cursor.execute("SELECT images FROM achievements WHERE id=%s", (id,))
    row = cursor.fetchone()
    if row and row[0]:
        for img in row[0].split(','):
            try:
                os.remove(os.path.join('static', 'uploads', img))
            except:
                pass

    # Delete record
    cursor.execute("DELETE FROM achievements WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()

    flash("Achievement deleted successfully.", "success")
    return redirect(url_for('manage_achievement'))



# Admin manage blogs
from forms import BlogForm
from datetime import datetime
# Admin dashboard – list + modals
@app.route('/admin/manage-blogs')
@admin_required
def manage_blog():
    conn = get_db_connection(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM blogs ORDER BY date DESC")
    blogs = cur.fetchall(); cur.close(); conn.close()

    # one BlogForm per post (prefilled) + one blank add_form
    forms = {}
    for b in blogs:
        f = BlogForm()
        f.title.data, f.content.data = b['title'], b['content']
        forms[b['id']] = f
    add_form = BlogForm()

    return render_template('admin/manage_blog.html',
                           blogs=blogs, forms=forms, add_form=add_form)

# Add
@app.route('/admin/add-blog', methods=['POST'])
@admin_required
def add_blog():
    add_form = BlogForm()
    if add_form.validate_on_submit():
        conn = get_db_connection(); cur = conn.cursor()
        cur.execute("INSERT INTO blogs (title, content, date) VALUES (%s,%s,%s)",
                    (add_form.title.data, add_form.content.data, datetime.now()))
        conn.commit(); cur.close(); conn.close()
        flash("Blog added!", "success")
    else:
        flash("Form error – blog not added.", "danger")
    return redirect(url_for('manage_blog'))

# Edit
@app.route('/admin/edit-blog/<int:id>', methods=['POST'])
@admin_required
def edit_blog(id):
    form = BlogForm()
    if form.validate_on_submit():
        conn = get_db_connection(); cur = conn.cursor()
        cur.execute("UPDATE blogs SET title=%s, content=%s WHERE id=%s",
                    (form.title.data, form.content.data, id))
        conn.commit(); cur.close(); conn.close()
        flash("Blog updated!", "success")
    else:
        flash("Form error – not updated.", "danger")
    return redirect(url_for('manage_blog'))

# Delete
@app.route('/admin/delete-blog/<int:id>', methods=['POST'])
@admin_required
def delete_blog(id):
    conn = get_db_connection(); cur = conn.cursor()
    cur.execute("DELETE FROM blogs WHERE id=%s", (id,))
    conn.commit(); cur.close(); conn.close()
    flash("Blog deleted!", "success")
    return redirect(url_for('manage_blog'))

# ---------- Public ----------
@app.route('/blog')
def blog():
    conn = get_db_connection(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM blogs ORDER BY date DESC")
    blogs = cur.fetchall(); cur.close(); conn.close()
    return render_template('blog.html', blogs=blogs)

@app.route('/blog/<int:id>')
def blog_detail(id):
    conn = get_db_connection(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM blogs WHERE id=%s", (id,))
    blog = cur.fetchone(); cur.close(); conn.close()
    if not blog:
        flash("Blog not found", "warning")
        return redirect(url_for('blog'))
    return render_template('blog_detail.html', blog=blog)


from forms import PurposeForm

UPLOAD_DIR = os.path.join("static", "uploads")

@app.route("/admin/purpose-section", methods=["GET", "POST"])
@admin_required
def admin_purpose_section():
    form = PurposeForm()
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    # --- Ensure default row exists (id = 1) ---
    cur.execute("SELECT * FROM purpose_section WHERE id = 1")
    purpose = cur.fetchone()
    if not purpose:
        cur.execute("""
            INSERT INTO purpose_section (id, heading, image_inspire, image_lead, image_impact)
            VALUES (1, 'On A Purpose Bigger Than Myself', '', '', '')
        """)
        conn.commit()
        purpose = {
            "heading": "On A Purpose Bigger Than Myself",
            "image_inspire": "", "image_lead": "", "image_impact": ""
        }

    # --- Helper to handle image upload ---
    def handle_upload(field_name, db_column):
        file = getattr(form, field_name).data
        current_filename = purpose.get(db_column, "")
        if file and file.filename:
            # Delete old file
            if current_filename:
                old_path = os.path.join(UPLOAD_DIR, current_filename)
                if os.path.exists(old_path):
                    os.remove(old_path)
            # Save new file
            ext = secure_filename(file.filename).rsplit(".", 1)[-1].lower()
            new_name = f"{uuid.uuid4().hex}.{ext}"
            file.save(os.path.join(UPLOAD_DIR, new_name))
            # Update DB
            cur.execute(f"UPDATE purpose_section SET {db_column}=%s WHERE id=1", (new_name,))
            return new_name
        return current_filename

    # --- On Form Submission ---
    if form.validate_on_submit():
        # Update heading text
        heading = form.heading.data.strip()
        cur.execute("UPDATE purpose_section SET heading=%s WHERE id=1", (heading,))

        # Upload images if provided
        purpose["image_inspire"] = handle_upload("image_inspire", "image_inspire")
        purpose["image_lead"]    = handle_upload("image_lead", "image_lead")
        purpose["image_impact"]  = handle_upload("image_impact", "image_impact")

        conn.commit()
        flash("Purpose section updated!", "success")

        # Re-fetch updated data to reflect changes
        cur.execute("SELECT * FROM purpose_section WHERE id = 1")
        purpose = cur.fetchone()

    # --- Close DB ---
    cur.close()
    conn.close()

    return render_template("admin/manage_purpose.html", form=form, purpose=purpose)


from forms import AlbumForm

UPLOAD_DIR = os.path.join("static", "uploads")

# ------------ List + Add / Edit -------------
@app.route("/admin/albums", methods=["GET", "POST"])
@admin_required      # if you have such a decorator
def manage_albums():
    form = AlbumForm()

    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)

    # If editing, ?id=<album_id> in query string
    album_id = request.args.get("id", type=int)
    album_to_edit = None
    if album_id:
        cur.execute("SELECT * FROM albums WHERE id=%s", (album_id,))
        album_to_edit = cur.fetchone()
        # Pre‑fill form on GET
        if request.method == "GET" and album_to_edit:
            form.id.data        = album_to_edit["id"]
            form.header.data    = album_to_edit["header"]
            form.subheader.data = album_to_edit["subheader"]

    # ---------- Handle Add / Update submit ----------
    if form.validate_on_submit():
        # helper to save uploaded files
        def save_files(files):
            saved = []
            for f in files:
                if f and f.filename:
                    ext = secure_filename(f.filename).rsplit(".", 1)[-1].lower()
                    fname = f"{uuid.uuid4().hex}.{ext}"
                    f.save(os.path.join(UPLOAD_DIR, fname))
                    saved.append(fname)
            return saved

        uploaded_files = [f for f in form.images.data if f and f.filename]
        new_filenames  = save_files(uploaded_files)

        if form.id.data:      # ----------- UPDATE -----------
            # keep previous images unless new ones uploaded
            cur.execute("SELECT images FROM albums WHERE id=%s", (form.id.data,))
            prev = cur.fetchone()
            prev_list = prev["images"].split(",") if prev and prev["images"] else []
            final_list = new_filenames if new_filenames else prev_list

            cur.execute("""
                UPDATE albums
                SET header=%s, subheader=%s, images=%s
                WHERE id=%s
            """, (form.header.data, form.subheader.data,
                  ",".join(final_list), form.id.data))
            flash("Album updated successfully!", "success")

        else:                 # ------------- ADD ------------
            cur.execute("""
                INSERT INTO albums (header, subheader, images)
                VALUES (%s, %s, %s)
            """, (form.header.data, form.subheader.data,
                  ",".join(new_filenames)))
            flash("New album added!", "success")

        conn.commit()
        return redirect(url_for("manage_albums"))

    # ---------- Fetch list for table / cards ----------
    cur.execute("SELECT * FROM albums ORDER BY id DESC")
    albums_db = cur.fetchall()
    for alb in albums_db:
        alb["image_list"] = alb["images"].split(",") if alb["images"] else []

    cur.close()
    conn.close()

    return render_template("admin/manage_album.html",
                           form=form,
                           albums=albums_db,
                           album_images=album_to_edit["images"].split(",") if album_to_edit else None)

# ------------- Delete route (optional) ---------------
@app.route("/admin/album/delete/<int:album_id>", methods=["POST"])
@admin_required
def delete_album(album_id):
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)

    # delete image files
    cur.execute("SELECT images FROM albums WHERE id=%s", (album_id,))
    row = cur.fetchone()
    if row and row["images"]:
        for fname in row["images"].split(","):
            fpath = os.path.join(UPLOAD_DIR, fname)
            if os.path.exists(fpath):
                os.remove(fpath)

    cur.execute("DELETE FROM albums WHERE id=%s", (album_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash("Album deleted.", "success")
    return redirect(url_for("manage_albums"))

# ------------ Public Albums page -------------
@app.route("/albums")
def albums():
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM albums ORDER BY id DESC")
    rows = cur.fetchall()
    for r in rows:
        r["image_list"] = r["images"].split(",") if r["images"] else []
    cur.close()
    conn.close()
    return render_template("album.html", albums=rows)

if __name__ == '__main__':
    app.run(debug=True)