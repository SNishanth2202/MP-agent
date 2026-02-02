const mongoose = require('mongoose');

const complaintSchema = new mongoose.Schema({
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
    default: 'REGISTERED',
    enum: ['REGISTERED', 'IN_PROGRESS', 'RESOLVED', 'REJECTED']
  },
  created_at: {
    type: Date,
    default: Date.now
  }
});

const Complaint = mongoose.model('Complaint', complaintSchema);

module.exports = Complaint;
