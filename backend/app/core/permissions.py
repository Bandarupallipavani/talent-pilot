"""Role-based access control. Roles are seeded into the `roles` table from this map."""

ROLES: dict[str, tuple[str, list[str]]] = {
    "super_admin": ("Platform administrator", ["*"]),
    "student": ("Job seeker / student", [
        "profile:own", "resume:own", "jobs:read", "matches:own", "applications:own", "email:own",
        "notifications:own", "career:own", "interview:own", "consent:own", "billing:own",
    ]),
    "agency_admin": ("Recruitment agency administrator", [
        "agency:manage", "students:agency", "requirements:agency", "hr:agency", "email:org", "shortlist:agency",
        "interviews:agency", "jobs:read", "billing:org", "analytics:org", "team:manage", "notifications:own",
    ]),
    "recruiter": ("Recruitment agency recruiter", [
        "students:agency", "requirements:agency", "hr:agency", "email:org", "shortlist:agency", "interviews:agency",
        "jobs:read", "analytics:org", "notifications:own",
    ]),
    "employer": ("Employer / HR user", [
        "employer:manage", "requirements:employer", "jobs:post", "candidates:shared", "interviews:employer",
        "jobs:read", "billing:org", "notifications:own",
    ]),
}


def has_permission(role: str, perm: str) -> bool:
    perms = ROLES.get(role, ("", []))[1]
    return "*" in perms or perm in perms


AGENCY_ROLES = {"agency_admin", "recruiter"}
