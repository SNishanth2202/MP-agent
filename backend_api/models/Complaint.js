
const mongoose = require('mongoose');

const ComplaintSchema = new mongoose.Schema({
    complaint_id: {
        type: String,
        required: true,
        unique: true
    },
    citizen_name: {
        type: String,
        required: true
    },
    mobile_number: {
        type: String,
        required: true
    },
    department: {
        type: String,
        required: true
    },
    complaint_category: {
        type: String,
        required: true
    },
    description: {
        type: String,
        required: true
    },
    location: {
        district: { type: String, required: true },
        ward: { type: String, required: true },
        pincode: { type: String, required: true }
    },
    status: {
        type: String,
        enum: ['REGISTERED', 'IN_PROGRESS', 'RESOLVED'],
        default: 'REGISTERED'
    },
    created_at: {
        type: Date,
        default: Date.now
    },
    last_updated: {
        type: Date,
        default: Date.now
    }
});

module.exports = mongoose.model('Complaint', ComplaintSchema);
