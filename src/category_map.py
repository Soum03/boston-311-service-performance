CATEGORIES = {
    "Trash & Sanitation": [
        "Litter & Debris", "Missed Waste Pick-up", "Improper Trash Storage", "Illegal Dumping or Disposal",
        "Trash Placed Out Early", "Overflowing Trash", "Sticker Request", "Construction Debris",
        "Student Move-In (Trash Collection)", "Broken Public Waste Receptacle", "Code Enforcement Collection",
        "Request New Public Waste Receptacle", "Overflowing or Un-kept Dumpster",
    ],
    "Streets, Sidewalks & Signs": [
        "Sidewalk Repair", "Pothole", "Illegally Blocked Sidewalk", "Utility Contractor Complaints",
        "Missing / Knocked Down Sign", "New / Modified Sign Request", "Unauthorized Signage", "Request New Markings",
        "Crosswalk Maintenance", "Lane Divider", "Road Marking Maintenance", "Request New Crosswalk",
        "Utility Casting Repair", "Missing Manhole Cover", "Fences/Guardrails/Bollards", "Damaged/Faded Sign",
        "Knocked Down Sign", "Bridge Maintenance", "Illegal Graffiti", "Unauthorized Vending", "Overgrown Weeds",
        "News Boxes", "Snow Plowing", "Emergency Responder Snow Plowing", "Bicycle Racks / Bicycle Parking", "Bluebikes",
    ],
    "Street Lights & Signals": [
        "Street Light Outage", "Street Light Other", "Street Light Knockdown", "Street Light Electrical Safety",
        "Traffic Signal Request", "Install New Signal", "Traffic Signal Knockdown",
    ],
    "Parking & Vehicles": [
        "Illegal Parking", "Abandoned Vehicles", "Illegal Yard Parking", "Abandoned Bicycles",
        "Parking Meter Repairs", "Municipal Lots", "Moving Permits",
    ],
    "Trees & Parks": [
        "Fallen Tree or Branches", "Pruning Request", "Park Groundskeeping", "Tree or Stump Removal",
        "Broken Park Equipment", "Planting Request", "Parks General Request", "Park Litter & Debris", "Ballfield Issue",
        "Park Overflowing Trash Can", "Park Light Outage", "Park Dead Animal", "Park Suggestions", "Park Graffiti",
        "Locked Gates", "Cemetery Maintenance",
    ],
    "Animals & Public Health": [
        "Domestic Animal Issue", "Dead Animal General", "Wild Animal Issue", "Needle Pickup", "Rat Activity", "Lost Pet",
        "Pest Infestation - Residential", "Unsanitary Conditions at Establishment", "Food Alert Unconfirmed",
        "Fire or Flood in Food Establishment",
    ],
    "Housing & Buildings": [
        "Unsatisfactory Living Conditions", "No Building Permit or Violation of Permit", "Building Maintenance Violations",
        "Insufficient Heat", "Building Contractor Complaint", "Unsafe Structure", "ISD Emergency Response",
        "Unsatisfactory Utilities - (Electrical, Plumbing) - Residential", "ISD Other", "Adjoining Property Construction",
        "Illegal Use and Occupancy of Property", "Displacement Emergency", "No Utilities (Electrical, Gas, Water)",
        "Exterior Complaint - Residential", "Illegal Work at a Legal Auto Body Shop", "Illegal Rooming House",
        "Sewage/Septic Back-Up", "Short Term Rental", "Cross Metering", "Smoke / Carbon Monoxide Detector", "Overcrowding",
    ],
    "General / Other": ["Other", "General Emergency", "OPC Public Inquiry", "PWD General", "Dropped Personal Item"],
}
TOPIC_TO_CATEGORY = {t: c for c, ts in CATEGORIES.items() for t in ts}
