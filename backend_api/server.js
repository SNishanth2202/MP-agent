const express = require('express');
const mongoose = require('mongoose');
const bodyParser = require('body-parser');
const Complaint = require('./models/Complaint');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(bodyParser.json());

// MongoDB Connection (Mock or Local)
// For demonstration, we'll try to connect to a local instance. 
// If not available, the app might crash, but the code structure is correct.
const MONGO_URI = 'mongodb://localhost:27017/mp_govt_complaints';

mongoose.connect(MONGO_URI, {
    useNewUrlParser: true,
    useUnifiedTopology: true
})
    .then(() => console.log('Connected to MongoDB'))
    .catch(err => console.error('MongoDB connection error:', err));

// --- Helper to Generate Complaint ID ---
function generateComplaintId() {
    const timestamp = Date.now().toString().slice(-6);
    const random = Math.floor(Math.random() * 1000).toString().padStart(3, '0');
    return `CMP-${timestamp}${random}`;
}

// --- POST /complaints ---
app.post('/complaints', async (req, res) => {
    try {
        const {
            citizen_name,
            mobile_number,
            department,
            complaint_category,
            description,
            location
        } = req.body;

        // Basic Validation
        if (!citizen_name || !mobile_number || !department || !description || !location) {
            return res.status(400).json({ error: 'Missing required fields' });
        }

        const complaint_id = generateComplaintId();

        const newComplaint = new Complaint({
            complaint_id,
            citizen_name,
            mobile_number,
            department,
            complaint_category,
            description,
            location
        });

        await newComplaint.save();

        res.status(201).json({
            complaint_id: newComplaint.complaint_id,
            status: newComplaint.status,
            created_at: newComplaint.created_at
        });

    } catch (error) {
        console.error('Error registering complaint:', error);
        res.status(500).json({ error: 'Internal Server Error' });
    }
});

// Start Server
app.listen(PORT, () => {
    console.log(`Server running on port ${PORT}`);
});

/*
EXAMPLE CURL REQUEST:

curl -X POST http://localhost:3000/complaints \
  -H "Content-Type: application/json" \
  -d '{
    "citizen_name": "Ravi Kumar",
    "mobile_number": "9876543210",
    "department": "Water",
    "complaint_category": "Leakage",
    "description": "Pipe burst in heavy rain",
    "location": {
      "district": "Bhopal",
      "ward": "12",
      "pincode": "462001"
    }
  }'
*/
