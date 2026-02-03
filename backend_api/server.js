const express = require('express');
const bodyParser = require('body-parser');
const connectDB = require('./config/db');
const complaintController = require('./controllers/complaintController');
const departmentController = require('./controllers/departmentController');
const jurisdictionController = require('./controllers/jurisdictionController');

// Models for Seeding
const Department = require('./models/Department');
const Jurisdiction = require('./models/Jurisdiction');

const app = express();
const PORT = process.env.PORT || 3000;

// Connect to Database
connectDB();

// Middleware
app.use(bodyParser.json());

// Seeder Function
const seedData = async () => {
    try {
        const deptCount = await Department.countDocuments();
        if (deptCount === 0) {
            await Department.insertMany([
                { name: "Water Supply" },
                { name: "Electricity" },
                { name: "Roads" },
                { name: "Sanitation" },
                { name: "Municipal Corporation" }
            ]);
            console.log("Departments Seeded");
        }

        const jurisCount = await Jurisdiction.countDocuments();
        if (jurisCount === 0) {
            await Jurisdiction.insertMany([
                { pincode: "452001", zone: "Indore West", office_code: "MP-IND-01" },
                { pincode: "452010", zone: "Indore East", office_code: "MP-IND-02" },
                { pincode: "462001", zone: "Bhopal Central", office_code: "MP-BHP-05" },
                { pincode: "462003", zone: "Bhopal North", office_code: "MP-BHP-07" },
                { pincode: "474001", zone: "Gwalior City", office_code: "MP-GWL-03" },
                { pincode: "482001", zone: "Jabalpur Main", office_code: "MP-JBP-01" }
            ]);
            console.log("Jurisdictions Seeded");
        }

    } catch (err) {
        console.error("Seeding Error:", err);
    }
};

// Seed on startup (non-blocking)
seedData();

/**
 * GET /departments
 * Get list of departments
 */
app.get('/departments', departmentController.getDepartments);

/**
 * GET /jurisdiction
 * Get jurisdiction details by pincode
 */
app.get('/jurisdiction', jurisdictionController.getJurisdiction);

/**
 * POST /complaints
 * Register a new complaint
 */
app.post('/complaints', complaintController.registerComplaint);

/**
 * GET /complaints/:complaint_id
 * Get complaint status and details
 */
app.get('/complaints/:complaint_id', complaintController.getComplaintStatus);

/**
 * PATCH /complaints/:complaint_id/status
 * Update complaint status
 */
app.patch('/complaints/:complaint_id/status', complaintController.updateComplaintStatus);

// Start Server
app.listen(PORT, () => {
    console.log(`Server running on port ${PORT}`);
});
