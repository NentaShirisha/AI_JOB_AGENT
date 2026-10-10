from django.contrib import admin

from .models import Candidate, CandidateSkill, Education, Experience

admin.site.register(Candidate)
admin.site.register(CandidateSkill)
admin.site.register(Experience)
admin.site.register(Education)
