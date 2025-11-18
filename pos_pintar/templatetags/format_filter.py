from django import template

register = template.Library()
@register.filter
def format_rupiah(value):
    try:
        return f"Rp {int(float(value)):,}".replace(",", ".")
    except (ValueError, TypeError):
        return "Rp 0"