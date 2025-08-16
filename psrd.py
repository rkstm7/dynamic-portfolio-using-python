from werkzeug.security import generate_password_hash

password = "admin@123"  # 👈 Change this to your desired password
hashed = generate_password_hash(password)
print("Paste this in your DB:", hashed)
