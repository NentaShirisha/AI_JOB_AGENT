from django.contrib.auth.hashers import Argon2PasswordHasher


class FastArgon2PasswordHasher(Argon2PasswordHasher):
    """Argon2id with OWASP's recommended minimum (19 MiB memory, 2 passes, 1 lane).

    Django's defaults (100 MiB, 8 lanes) and PBKDF2's 1.2M iterations take several
    seconds on a small hosting CPU; this stays within OWASP guidance while signing
    in quickly. Existing PBKDF2 hashes still verify and are upgraded on next login.
    """

    time_cost = 2
    memory_cost = 19456  # KiB
    parallelism = 1
