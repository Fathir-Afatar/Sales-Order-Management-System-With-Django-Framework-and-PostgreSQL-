from pos_pintar.models.master import Member

def member_filter():
    all_member = Member.objects.all()
    tipe_values = sorted(set(m.tipe for m in all_member if m.tipe))
    ranting_values = sorted(set(m.ranting for m in all_member if m.ranting))
    return tipe_values, ranting_values
