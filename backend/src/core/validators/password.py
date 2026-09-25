# Password length policy, shared by the API schemas and the auth module.
PASSWORD_MIN_LENGTH = 8
# Upper bound so huge inputs cannot be used to overload the (deliberately slow) Argon2 hashing
PASSWORD_MAX_LENGTH = 128
