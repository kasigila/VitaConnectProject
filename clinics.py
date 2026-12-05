# The clinic lookup part of VitaConnect.
# Once the assessment says how quickly someone should be seen, the next
# question is always "seen where?" So this file holds a small directory
# of clinics and two simple ways to search it.
#
# Important: every clinic below is SAMPLE DATA. I made the names and
# areas up as placeholders so the search logic can be shown and tested.
# The phone numbers are placeholder style on purpose. Real clinic data
# would come from a verified directory before this was used for real,
# and I was not about to invent a real clinic's phone number.

SAMPLE_CLINICS = [
    {
        "name": "Sample Clinic - Downtown",
        "area": "Downtown",
        "type": "General practice",
        "phone": "000-000-0001 (sample)",
        "telemedicine": True,
    },
    {
        "name": "Sample Urgent Care - Downtown",
        "area": "Downtown",
        "type": "Urgent care",
        "phone": "000-000-0002 (sample)",
        "telemedicine": False,
    },
    {
        "name": "Sample Clinic - North End",
        "area": "North End",
        "type": "General practice",
        "phone": "000-000-0003 (sample)",
        "telemedicine": True,
    },
    {
        "name": "Sample Family Health - East Side",
        "area": "East Side",
        "type": "Family health",
        "phone": "000-000-0004 (sample)",
        "telemedicine": True,
    },
    {
        "name": "Sample Clinic - West Side",
        "area": "West Side",
        "type": "General practice",
        "phone": "000-000-0005 (sample)",
        "telemedicine": False,
    },
    {
        "name": "Sample Telehealth Service - Online",
        "area": "Online",
        "type": "Telemedicine only",
        "phone": "000-000-0006 (sample)",
        "telemedicine": True,
    },
]


def get_all_clinics():
    # Just hand back the whole sample directory. I return copies so a
    # caller changing a dict does not quietly change the original list.
    return [dict(clinic) for clinic in SAMPLE_CLINICS]


def find_clinics(area=None, telemedicine=None):
    """
    Search the sample directory.

    area: match on the area name, case does not matter
    telemedicine: True for only clinics that offer telemedicine,
                  False for only in-person ones, None for either
    """
    results = get_all_clinics()

    if area:
        area = str(area).strip().lower()
        results = [c for c in results if c["area"].lower() == area]

    if telemedicine is not None:
        results = [c for c in results if c["telemedicine"] == bool(telemedicine)]

    return results
