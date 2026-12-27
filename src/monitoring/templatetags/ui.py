from django import template
from monitoring.navigation import tr, workflows, roles
from monitoring.workflow import actions

register = template.Library()
register.simple_tag(tr, name="t")


@register.filter
def action_text(key):
    return actions().get(key, key)


@register.filter
def role_text(key):
    return roles().get(key, key)


@register.filter
def state(key):
    return workflows().get(key, key)
