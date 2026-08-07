# Local application
from pos_pintar.models.master import Member

def member_filter():
    """
    Extract unique, sorted values for member classification filters.

    NOTE: This function extracts dropdown/filter options from the 
    Member model.
    - 'tipe' translates to 'type'
    - 'ranting' translates to 'branch' (organizational subdivision)

    Returns:
        tuple: A tuple containing two lists:
            - list[str]: Sorted unique member types.
            - list[str]: Sorted unique member branches.
    """
    all_member = Member.objects.all()
    tipe_values = sorted(set(m.tipe for m in all_member if m.tipe))
    ranting_values = sorted(set(m.ranting for m in all_member if m.ranting))
    return tipe_values, ranting_values
