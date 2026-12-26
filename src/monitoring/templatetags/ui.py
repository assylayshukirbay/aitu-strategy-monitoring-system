from django import template
from monitoring.views import tr

register = template.Library()
register.simple_tag(tr, name="t")
