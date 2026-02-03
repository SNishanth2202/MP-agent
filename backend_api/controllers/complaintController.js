const crypto = require('crypto');
const Complaint = require('../models/Complaint');

// Helper to generate unique Complaint ID (Format: CMP-XXXXXX)
const generateComplaintId = () => {
    const randomSuffix = crypto.randomBytes(3).toString('hex').toUpperCase();
    return `CMP-${randomSuffix}`;
};

/**
 * Register a new complaint
 */
exports.registerComplaint = async (req, res) => {
    try {
        const {
            citizen_name,
            mobile_number,
            department,
            complaint_category,
            description,
            location
        } = req.body;

        // 1. Validate required fields
        if (!citizen_name || !mobile_number || !department || !complaint_category || !description || !location) {
            return res.status(400).json({ error: 'Missing required fields' });
        }

        // Validate location fields
        if (!location.district || !location.ward || !location.pincode) {
            return res.status(400).json({ error: 'Missing required location fields (district, ward, pincode)' });
        }

        // 2. Generate Complaint Data
        const complaintId = generateComplaintId();

        const newComplaint = await Complaint.create({
            complaint_id: complaintId,
            status: "REGISTERED",
            citizen_name,
            mobile_number,
            department,
            complaint_category,
            description,
            location
        });

        // 3. Return Response
        const responsePayload = {
            complaint_id: newComplaint.complaint_id,
            status: newComplaint.status,
            created_at: newComplaint.created_at
        };

        return res.status(201).json(responsePayload);

    } catch (error) {
        console.error("Error processing complaint:", error);
        return res.status(500).json({ error: 'Internal Server Error' });
    }
};

/**
 * Get complaint status and details
 */
exports.getComplaintStatus = async (req, res) => {
    try {
        const { complaint_id } = req.params;

        // Find complaint in DB
        const complaint = await Complaint.findOne({ complaint_id: complaint_id });

        if (!complaint) {
            return res.status(404).json({ error: 'Complaint not found' });
        }

        // Return specific response format
        const responsePayload = {
            complaint_id: complaint.complaint_id,
            status: complaint.status,
            department: complaint.department,
            last_updated: complaint.last_updated || complaint.created_at
        };

        return res.json(responsePayload);

    } catch (error) {
        console.error("Error fetching complaint:", error);
        return res.status(500).json({ error: 'Internal Server Error' });
    }
};

/**
 * Update complaint status
 */
exports.updateComplaintStatus = async (req, res) => {
    try {
        const { complaint_id } = req.params;
        const { status } = req.body;

        // Allowed statuses
        const ALLOWED_STATUSES = ['REGISTERED', 'IN_PROGRESS', 'RESOLVED'];

        // Validate status
        if (!status || !ALLOWED_STATUSES.includes(status)) {
            return res.status(400).json({
                error: `Invalid status. Allowed values: ${ALLOWED_STATUSES.join(', ')}`
            });
        }

        // Update status and timestamp
        const complaint = await Complaint.findOneAndUpdate(
            { complaint_id: complaint_id },
            {
                status: status,
                last_updated: Date.now()
            },
            { new: true } // Return updated doc
        );

        if (!complaint) {
            return res.status(404).json({ error: 'Complaint not found' });
        }

        // Return updated response
        return res.json({
            complaint_id: complaint.complaint_id,
            status: complaint.status,
            last_updated: complaint.last_updated
        });

    } catch (error) {
        console.error("Error updating complaint status:", error);
        return res.status(500).json({ error: 'Internal Server Error' });
    }
};
