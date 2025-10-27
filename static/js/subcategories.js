/**
 * Shared subcategory mapping for therapy training categories
 * Used across multiple HTML pages to avoid duplication
 */

const SUBCATEGORIES = {
    "Abuse & Discrimination": [
        "Physical abuse", "Sexual abuse", "Emotional abuse", 
        "Gender-based trauma and discrimination", "Caste-based trauma and discrimination"
    ],
    "Student Life": [
        "Study skills", "Exam-related stress", "Low academic performance", "Adjustment issues"
    ],
    "Work & Careers": [
        "Career shifts", "Career confusion", "Work-related stress", "Interview preparation",
        "Entrepreneurship", "Job loss", "Work-life balance", "Workplace conflicts", "Financial or pay-related concerns"
    ],
    "LGBTQIA+ Journeys": [
        "Identity or orientation confusion", "Discrimination", "Coming out"
    ],
    "Love & Relationships": [
        "Relationship issues", "Premarital concerns", "Marital adjustment issues",
        "Extramarital relationships", "Divorce or separation", "Parental relationships",
        "Friendships", "Sibling or extended family issues", "Grief and bereavement", "Parenting and children"
    ],
    "Mental Health": [
        "Depression and bipolar disorder", "Eating disorders", "Substance use disorders",
        "Trauma and PTSD", "Personality disorders", "Schizophrenia spectrum disorders",
        "ADHD", "Gaming or internet dependence", "Anxiety, OCD, panic, phobias, or generalized anxiety"
    ],
    "Self & Growth": [
        "Time management", "Loneliness", "Overthinking", "Focus and concentration",
        "Self-esteem", "Confidence", "Anger", "Decision-making", "Procrastination"
    ],
    "Sexuality & Desire": [
        "Porn", "Masturbation", "Sexual curiosity"
    ]
};

/**
 * Update subcategory dropdown based on selected category
 * @param {string} category - Selected category
 * @param {string} subcategorySelectId - ID of subcategory select element
 */
function updateSubcategories(category, subcategorySelectId = 'subcategory') {
    const subcategorySelect = document.getElementById(subcategorySelectId);
    if (!subcategorySelect) {
        console.error(`Subcategory select element with ID '${subcategorySelectId}' not found`);
        return;
    }

    // Clear existing options
    subcategorySelect.innerHTML = '<option value="">Select Subcategory</option>';

    // Add options for selected category
    if (category && SUBCATEGORIES[category]) {
        SUBCATEGORIES[category].forEach(subcategory => {
            const option = document.createElement('option');
            option.value = subcategory;
            option.textContent = subcategory;
            subcategorySelect.appendChild(option);
        });
    }
}

/**
 * Get subcategories for a specific category
 * @param {string} category - Category name
 * @returns {Array<string>} Array of subcategories
 */
function getSubcategories(category) {
    return SUBCATEGORIES[category] || [];
}

/**
 * Get all available categories
 * @returns {Array<string>} Array of category names
 */
function getCategories() {
    return Object.keys(SUBCATEGORIES);
}

// Make functions available globally
window.updateSubcategories = updateSubcategories;
window.getSubcategories = getSubcategories;
window.getCategories = getCategories;
window.SUBCATEGORIES = SUBCATEGORIES;
