
const mongoose = require('mongoose');
const dotenv = require('dotenv');

// Load env vars
dotenv.config();

// Connect to DB
const connectDB = async () => {
    try {
        const conn = await mongoose.connect(process.env.MONGO_URI || 'mongodb://localhost:27017/mp_agent_db');
        console.log(`MongoDB Connected: ${conn.connection.host}`);
    } catch (err) {
        console.error(`Error: ${err.message}`);
        process.exit(1);
    }
};

// Load Models
const Complaint = require('./models/Complaint');
const Department = require('./models/Department');
const Jurisdiction = require('./models/Jurisdiction');

// Data
const departments = [
    { name: "Water Supply" },
    { name: "Electricity" },
    { name: "Roads" },
    { name: "Sanitation" },
    { name: "Municipal Corporation" }
];

const jurisdictions = [
    { pincode: "452001", zone: "Indore West", office_code: "MP-IND-01" },
    { pincode: "452010", zone: "Indore East", office_code: "MP-IND-02" },
    { pincode: "462001", zone: "Bhopal Central", office_code: "MP-BHP-05" },
    { pincode: "462003", zone: "Bhopal North", office_code: "MP-BHP-07" },
    { pincode: "474001", zone: "Gwalior City", office_code: "MP-GWL-03" },
    { pincode: "482001", zone: "Jabalpur Main", office_code: "MP-JBP-01" }
];

// Fixed IDs for easier testing
const sampleComplaints = [
    {
        complaint_id: "CMP-1001",
        citizen_name: "Ramesh Gupta",
        mobile_number: "9876543210",
        department: "Sanitation",
        complaint_category: "Garbage Collection",
        description: "Garbage truck has not visited Sector 4 for 3 days.",
        location: { district: "Indore", ward: "12", pincode: "452001" },
        status: "REGISTERED"
    },
    {
        complaint_id: "CMP-1002",
        citizen_name: "Anita Desai",
        mobile_number: "9123456780",
        department: "Water Supply",
        complaint_category: "No Water",
        description: "No water supply in the morning since yesterday.",
        location: { district: "Bhopal", ward: "05", pincode: "462001" },
        status: "IN_PROGRESS"
    },
    {
        complaint_id: "CMP-1003",
        citizen_name: "Suresh Kumar",
        mobile_number: "9988776655",
        department: "Electricity",
        complaint_category: "Street Light",
        description: "Street light near Main Market is flickering.",
        location: { district: "Gwalior", ward: "08", pincode: "474001" },
        status: "RESOLVED"
    },
    {
        complaint_id: "CMP-1004",
        citizen_name: "Priya Sharma",
        mobile_number: "8877665544",
        department: "Roads",
        complaint_category: "Potholes",
        description: "Large pothole causing traffic jam near Railway Station.",
        location: { district: "Indore", ward: "02", pincode: "452010" },
        status: "REGISTERED"
    },
    {
        complaint_id: "CMP-1005",
        citizen_name: "Vikram Singh",
        mobile_number: "7766554433",
        department: "Municipal Corporation",
        complaint_category: "Stray Dogs",
        description: "Increase in stray dog menace in residential colony.",
        location: { district: "Jabalpur", ward: "15", pincode: "482001" },
        status: "IN_PROGRESS"
    }
];

const importData = async () => {
    await connectDB();

    try {
        console.log("Cleaning existing data...");
        await Complaint.deleteMany();
        await Department.deleteMany();
        await Jurisdiction.deleteMany();

        console.log("Seeding Departments...");
        await Department.insertMany(departments);

        console.log("Seeding Jurisdictions...");
        await Jurisdiction.insertMany(jurisdictions);

        console.log("Seeding Complaints...");
        // Add timestamps
        const complaintsWithDates = sampleComplaints.map(c => ({
            ...c,
            created_at: new Date(),
            last_updated: new Date()
        }));
        await Complaint.insertMany(complaintsWithDates);

        console.log("Data Imported Successfully! Use IDs: CMP-1001 to CMP-1005");
        process.exit();
    } catch (err) {
        console.error(err);
        process.exit(1);
    }
};

importData();
