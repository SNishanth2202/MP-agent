
const mongoose = require('mongoose');

const JurisdictionSchema = new mongoose.Schema({
    pincode: {
        type: String,
        required: true,
        unique: true
    },
    zone: {
        type: String,
        required: true
    },
    office_code: {
        type: String,
        required: true
    }
});

module.exports = mongoose.model('Jurisdiction', JurisdictionSchema);
