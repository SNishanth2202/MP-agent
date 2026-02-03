
const Jurisdiction = require('../models/Jurisdiction');

/**
 * Get jurisdiction details by pincode
 */
exports.getJurisdiction = async (req, res) => {
    try {
        const { pincode } = req.query;

        if (!pincode) {
            return res.status(400).json({ error: 'Pincode is required' });
        }

        const details = await Jurisdiction.findOne({ pincode: pincode });

        if (!details) {
            return res.status(404).json({ error: 'Jurisdiction details not found for this pincode' });
        }

        return res.json({
            pincode: details.pincode,
            zone: details.zone,
            office_code: details.office_code
        });

    } catch (error) {
        console.error("Error fetching jurisdiction:", error);
        return res.status(500).json({ error: 'Internal Server Error' });
    }
};
