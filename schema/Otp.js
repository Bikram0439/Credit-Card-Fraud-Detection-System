const mongoose = require("mongoose");

const OtpSchema = new mongoose.Schema({
  transactionId: {
    type: String,
    required: true,
    index: true,
  },
  otpHash: {
    type: String,
    required: true,
  },
  phone: {
    type: String,
    sparse: true,
  },
  email: {
    type: String,
    sparse: true,
  },
  customerId: {
    type: String,
    index: true,
  },
  attempts: {
    type: Number,
    default: 0,
    min: 0,
    max: 5,
  },
  maxAttempts: {
    type: Number,
    default: 3,
  },
  expiresAt: {
    type: Date,
    required: true,
    index: { expires: 0 }, // TTL index
  },
  createdAt: {
    type: Date,
    default: Date.now,
  },
  ipAddress: {
    type: String,
  },
  userAgent: {
    type: String,
  },
});

// Compound index for faster lookups
OtpSchema.index({ transactionId: 1, createdAt: -1 });
OtpSchema.index({ phone: 1, expiresAt: 1 });
OtpSchema.index({ email: 1, expiresAt: 1 });

module.exports = mongoose.model("Otp", OtpSchema);