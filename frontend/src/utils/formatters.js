export const ENUM_LABELS = {
    // Scope
    "intra_university": "Intra-university",
    "inter_university": "Inter-university",
    "public": "Public",
    
    // Venue Status
    "not_applicable": "Not applicable",
    "member_can_reserve": "Member can reserve",
    "available_not_reserved": "Available but not reserved",
    "approval_required": "Approval required",
    "no_venue_identified": "No venue identified",
    
    // Categories
    "design_challenge": "Design challenge",
    "coding_challenge": "Coding challenge",
    "member_learning_session": "Member learning session",
    "project_showcase": "Project showcase",
    "networking_event": "Networking event",
};

export const formatEnumLabel = (value) => {
    if (!value) return "";
    return ENUM_LABELS[value] || value;
};
