
const Department = require('../models/Department');

/**
 * Get list of departments
 */
exports.getDepartments = async (req, res) => {
    try {
        const departments = await Department.find({});
        // Return array of strings to match previous API contract
        return res.json(departments.map(d => d.name));
    } catch (err) {
        return res.status(500).json({ error: 'Server Error' });
    }
};
