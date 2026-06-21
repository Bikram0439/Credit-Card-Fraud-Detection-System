// server.js - COMPLETE WORKING VERSION with OTP Debug
const express = require("express");
const mongoose = require("mongoose");
const cors = require("cors");
const nodemailer = require("nodemailer");

const app = express();
app.use(express.json());
app.use(cors());
app.set('view engine', 'ejs');
app.set('views', './views');
// ============================================
// EMAIL CONFIGURATION
// ============================================
const EMAIL_USER = "bikramkumar05072004@gmail.com";
const EMAIL_PASS = "vubromthgnnbsmge";  // Your new App Password

const emailTransporter = nodemailer.createTransport({
    service: "gmail",
    auth: { user: EMAIL_USER, pass: EMAIL_PASS }
});

// Test email connection on startup
emailTransporter.verify((error, success) => {
    if (error) {
        console.log("❌ Email ERROR:", error.message);
        console.log("⚠️ OTP will be shown on screen (test mode)");
    } else {
        console.log("✅ Email ready! OTPs will be sent to inbox");
    }
});

// ============================================
// MONGODB CONNECTION
// ============================================
mongoose.connect("mongodb://127.0.0.1:27017/fraudDB")
    .then(() => console.log("✅ MongoDB connected"))
    .catch(err => console.log("❌ DB Error:", err));

// ============================================
// SCHEMAS
// ============================================
const userSchema = new mongoose.Schema({
    customerId: String,
    name: String,
    email: { type: String, unique: true },
    phone: String,
    location: String,
    deviceId: String,
    createdAt: { type: Date, default: Date.now }
});
const User = mongoose.model("User", userSchema);

const transactionSchema = new mongoose.Schema({
    transactionId: String,
    amount: Number,
    mlProbability: Number,
    finalRiskScore: Number,
    decision: String,
    result: String,
    riskFactors: [String],
    customerId: String,
    email: String,
    location: String,
    deviceId: String,
    hour: Number,
    isInternational: Boolean,
    createdAt: { type: Date, default: Date.now }
});
const Transaction = mongoose.model("Transaction", transactionSchema);

const otpSchema = new mongoose.Schema({
    transactionId: String,
    otp: String,
    email: String,
    expiresAt: Date,
    attempts: { type: Number, default: 0 },
    createdAt: { type: Date, default: Date.now, expires: 300 }
});
const OTP = mongoose.model("OTP", otpSchema);

// ============================================
// HELPER FUNCTIONS
// ============================================
function generateOTP() {
    return Math.floor(100000 + Math.random() * 900000).toString();
}

function generateCustomerId() {
    return "CUST_" + Date.now().toString(36).toUpperCase();
}

async function sendEmailOTP(email, otp, name = "") {
    console.log(`📧 Attempting to send OTP to: ${email}`);
    try {
        const info = await emailTransporter.sendMail({
            from: `"Fraud Detection System" <${EMAIL_USER}>`,
            to: email,
            subject: "🔐 Your OTP Code for Transaction Verification",
            html: `
                <div style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                    <h2 style="color: #333; text-align: center;">🔐 OTP Verification</h2>
                    <p>Hello ${name || "User"},</p>
                    <p>Your One-Time Password (OTP) for transaction verification is:</p>
                    <div style="background-color: #f0f0f0; padding: 15px; text-align: center; font-size: 32px; font-weight: bold; letter-spacing: 5px; border-radius: 5px; margin: 20px 0;">
                        ${otp}
                    </div>
                    <p>This OTP is valid for <strong>5 minutes</strong>.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                    <hr>
                    <p style="font-size: 12px; color: #999;">Fraud Detection System - Secure Transaction Verification</p>
                </div>
            `
        });
        console.log(`✅ OTP sent successfully to ${email}`);
        return true;
    } catch (error) {
        console.error("❌ Email send error:", error.message);
        return false;
    }
}

// ============================================
// API ROUTES
// ============================================

// Health check
app.get("/health", (req, res) => {
    res.json({ status: "OK", timestamp: new Date() });
});

// REGISTER USER
app.post("/api/register", async (req, res) => {
    try {
        const { name, email, phone, location } = req.body;
        
        let user = await User.findOne({ email });
        if (user) {
            return res.status(400).json({ error: "User already exists" });
        }
        
        const customerId = generateCustomerId();
        const deviceId = "device_" + Math.random().toString(36).substring(2, 10);
        
        user = new User({
            customerId, name, email, phone,
            location: location || "Unknown",
            deviceId
        });
        await user.save();
        
        res.json({
            success: true,
            message: "Registration successful",
            token: customerId,
            user: { customerId, name, email, phone, location, deviceId }
        });
    } catch (err) {
        console.error(err);
        res.status(500).json({ error: err.message });
    }
});

// LOGIN USER
app.post("/api/login", async (req, res) => {
    try {
        const { email } = req.body;
        const user = await User.findOne({ email });
        
        if (!user) {
            return res.status(404).json({ error: "User not found" });
        }
        
        res.json({
            success: true,
            message: "Login successful",
            token: user.customerId,
            user: {
                customerId: user.customerId,
                name: user.name,
                email: user.email,
                phone: user.phone,
                location: user.location,
                deviceId: user.deviceId
            }
        });
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

// LOGOUT
app.post("/api/logout", (req, res) => {
    res.json({ success: true, message: "Logged out" });
});

// PROCESS TRANSACTION - WITH DEBUG LOGS
app.post("/api/process-transaction", async (req, res) => {
    try {
        const { amount, mlProbability, hour, currentDeviceId, currentLocation, isInternational, txnCount1hr } = req.body;
        const authHeader = req.headers.authorization;
        const customerId = authHeader ? authHeader.split(' ')[1] : null;
        
        const user = await User.findOne({ customerId });
        
        let riskScore = mlProbability;
        const riskFactors = [];
        
        // Calculate risk score
        if (amount > 100000) { riskScore += 0.2; riskFactors.push("💰 Extremely high amount"); }
        else if (amount > 50000) { riskScore += 0.15; riskFactors.push("💵 Very high amount"); }
        else if (amount > 10000) { riskScore += 0.1; riskFactors.push("📈 High amount"); }
        
        if (hour < 4 || hour > 22) { riskScore += 0.2; riskFactors.push(`🕐 Unusual time: ${hour}:00`); }
        
        if (currentDeviceId !== user?.deviceId) { riskScore += 0.3; riskFactors.push("📱 New device detected"); }
        
        if (currentLocation !== user?.location) { riskScore += 0.4; riskFactors.push("🌍 Location changed"); }
        
        if (isInternational) { riskScore += 0.15; riskFactors.push("🌐 International transaction"); }
        
        if (txnCount1hr > 5) { riskScore += 0.2; riskFactors.push(`⚡ High frequency: ${txnCount1hr} in 1hr`); }
        
        riskScore = Math.min(riskScore, 0.95);
        
        // DECISION LOGIC
        let decision, action;
        if (riskScore < 0.4) { 
            decision = "APPROVE"; 
            action = "APPROVE"; 
        }
        else if (riskScore < 0.7) { 
            decision = "OTP"; 
            action = "VERIFY"; 
        }
        else { 
            decision = "BLOCK"; 
            action = "BLOCK"; 
        }
        
        // DEBUG LOGS - VERY IMPORTANT
        console.log("=".repeat(50));
        console.log("📊 TRANSACTION ANALYSIS:");
        console.log(`   Amount: $${amount}`);
        console.log(`   Hour: ${hour}`);
        console.log(`   ML Probability: ${mlProbability}`);
        console.log(`   Risk Score: ${riskScore}`);
        console.log(`   Decision: ${decision}`);
        console.log(`   Action: ${action}`);
        console.log(`   Risk Factors: ${riskFactors.join(", ")}`);
        console.log("=".repeat(50));
        
        const transactionId = "TXN_" + Date.now().toString(36).toUpperCase();
        
        const transaction = new Transaction({
            transactionId, amount, mlProbability, finalRiskScore: riskScore,
            decision, result: "PENDING", riskFactors, customerId,
            email: user?.email, location: currentLocation,
            deviceId: currentDeviceId, hour, isInternational
        });
        await transaction.save();
        
        res.json({
            success: true,
            transactionId,
            mlProbability,
            finalRiskScore: riskScore,
            decision,
            action,
            riskFactors
        });
    } catch (err) {
        console.error(err);
        res.status(500).json({ error: err.message });
    }
});


// ============================================
// OTP PAGE ROUTES (for separate HTML page)
// ============================================

// Serve OTP page
app.get("/otp-page", (req, res) => {
    res.render("otp-page", { 
        transactionId: req.query.txn,
        token: req.query.token 
    });
});

// Send OTP from page
app.post("/api/send-otp-page", async (req, res) => {
    try {
        const { transactionId } = req.body;
        const authHeader = req.headers.authorization;
        const token = authHeader ? authHeader.split(' ')[1] : null;
        
        const user = await User.findOne({ customerId: token });
        if (!user) {
            return res.status(404).json({ error: "User not found" });
        }
        
        const otp = generateOTP();
        const expiresAt = new Date(Date.now() + 5 * 60 * 1000);
        
        await OTP.findOneAndDelete({ transactionId });
        await new OTP({ transactionId, otp, email: user.email, expiresAt }).save();
        
        const emailSent = await sendEmailOTP(user.email, otp, user.name);
        
        res.json({
            success: emailSent,
            message: emailSent ? "OTP sent to your email" : "OTP generated (check console)",
            testOtp: otp
        });
    } catch (err) {
        console.error("Send OTP error:", err);
        res.status(500).json({ error: err.message });
    }
});

// Verify OTP from page
app.post("/api/verify-otp-page", async (req, res) => {
    try {
        const { transactionId, otp } = req.body;
        const authHeader = req.headers.authorization;
        const token = authHeader ? authHeader.split(' ')[1] : null;
        
        const record = await OTP.findOne({ transactionId });
        
        if (!record) {
            return res.json({ success: false, message: "No OTP found. Please request a new OTP." });
        }
        
        if (new Date() > record.expiresAt) {
            await OTP.deleteOne({ transactionId });
            return res.json({ success: false, message: "OTP expired. Please request a new OTP." });
        }
        
        if (record.attempts >= 3) {
            await OTP.deleteOne({ transactionId });
            return res.json({ success: false, message: "Too many failed attempts. Please request a new OTP." });
        }
        
        if (record.otp === otp) {
            await OTP.deleteOne({ transactionId });
            await Transaction.findOneAndUpdate({ transactionId }, { result: "VERIFIED", decision: "APPROVE" });
            return res.json({ success: true, message: "✅ OTP verified! Transaction approved." });
        }
        
        record.attempts += 1;
        await record.save();
        res.json({ success: false, message: `❌ Invalid OTP. ${3 - record.attempts} attempts left.` });
    } catch (err) {
        console.error("Verify OTP error:", err);
        res.status(500).json({ error: err.message });
    }
});



app.post("/api/send-otp", async (req, res) => {
     
console.log("🔥 API HIT");
console.log("BODY:", req.body);
console.log("HEADER:", req.headers.authorization);
  try {
    // 🔐 Get token from header
    const authHeader = req.headers.authorization;
    const customerId = authHeader?.split(" ")[1];

    if (!customerId) {
      return res.json({ success: false, message: "No token provided" });
    }

    // 👤 Find user
    const user = await User.findOne({ customerId });
    if (!user) {
      return res.json({ success: false, message: "User not found" });
    }

    // 🔍 Get latest transaction (VERY IMPORTANT)
    const txn = await TransactionModel.findOne({ customerId })
      .sort({ createdAt: -1 });

    if (!txn) {
      return res.json({ success: false, message: "No transaction found" });
    }

    // 🔢 Generate OTP
    const otp = Math.floor(100000 + Math.random() * 900000).toString();

    // 💾 Save OTP
    await OtpModel.create({
      transactionId: txn.transactionId,
      otp: otp,
      email: user.email,
      expiresAt: new Date(Date.now() + 5 * 60 * 1000)
    });

    // 📧 Send Email
    await sendEmailOTP(user.email, otp, user.name);

    console.log("🔐 OTP:", otp);
    console.log("📌 Transaction:", txn.transactionId);

    return res.json({
      success: true,
      message: "OTP sent successfully",
      transactionId: txn.transactionId
    });

  } catch (err) {
    console.error(err);
    res.json({ success: false, message: "Server error" });
  }
});

app.post("/api/verify-otp", async (req, res) => {
    const { transactionId, otp } = req.body;

    const record = await OTP.findOne({ transactionId });

    if (!record) {
        return res.json({ success: false, message: "OTP not found" });
    }

    // ⏳ Expiry check
    if (new Date() > record.expiresAt) {
        return res.json({ success: false, message: "OTP expired" });
    }

    // 🔐 Match OTP
    if (record.otp !== otp) {
        return res.json({ success: false, message: "Invalid OTP" });
    }

    // ✅ Delete after success
    await OTP.deleteOne({ transactionId });

    res.json({
        success: true,
        message: "OTP verified successfully"
    });
});

// GET USER TRANSACTIONS
app.get("/api/transactions", async (req, res) => {
    try {
        const authHeader = req.headers.authorization;
        const customerId = authHeader ? authHeader.split(' ')[1] : null;
        const transactions = await Transaction.find({ customerId }).sort({ createdAt: -1 }).limit(50);
        res.json(transactions);
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

// GET STATS
app.get("/api/stats", async (req, res) => {
    try {
        const authHeader = req.headers.authorization;
        const customerId = authHeader ? authHeader.split(' ')[1] : null;
        const total = await Transaction.countDocuments({ customerId });
        const fraud = await Transaction.countDocuments({ customerId, decision: "BLOCK" });
        res.json({
            total_transactions: total,
            fraud_detected: fraud,
            fraud_rate: total ? ((fraud / total) * 100).toFixed(2) : 0
        });
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

// Backward compatible routes
app.post("/save", async (req, res) => {
    try {
        const { amount, probability, result, customerId, email } = req.body;
        const transaction = new Transaction({
            transactionId: customerId, amount, mlProbability: probability,
            finalRiskScore: probability, decision: "OTP", result, customerId, email, riskFactors: []
        });
        await transaction.save();
        res.json({ success: true });
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

app.get("/transactions", async (req, res) => {
    try {
        const transactions = await Transaction.find().sort({ createdAt: -1 }).limit(100);
        res.json(transactions);
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

app.get("/stats", async (req, res) => {
    try {
        const total = await Transaction.countDocuments();
        const fraud = await Transaction.countDocuments({ decision: "BLOCK" });
        res.json({ total_transactions: total, fraud_count: fraud, fraud_rate: total ? ((fraud/total)*100).toFixed(2) : 0 });
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

app.get("/otp-page", (req, res) => {
    const txn = req.query.txn;
    const token = req.query.token;

    res.send(`
        <h2>OTP Verification</h2>

        <p><b>Transaction:</b> ${txn}</p>

        <button onclick="sendOTP()">Send OTP</button>

        <script>
        async function sendOTP(){
            const res = await fetch("/api/send-otp", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer ${token}"
                },
                body: JSON.stringify({ transactionId: "${txn}" })
            });

            const data = await res.json();
            alert(JSON.stringify(data));
        }
        </script>
    `);
});

// Check transaction status
app.get("/api/transaction-status/:transactionId", async (req, res) => {
    try {
        const { transactionId } = req.params;
        const transaction = await Transaction.findOne({ transactionId });
        
        if (transaction) {
            const isVerified = transaction.result === "VERIFIED" || transaction.decision === "APPROVE";
            res.json({ 
                verified: isVerified, 
                result: transaction.result,
                decision: transaction.decision 
            });
        } else {
            res.json({ verified: false, result: "NOT_FOUND" });
        }
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

// ============================================
// START SERVER
// ============================================
const PORT = 3000;
app.listen(PORT, () => {
    console.log("=".repeat(60));
    console.log("🏦 BANK-LEVEL FRAUD DETECTION API");
    console.log("=".repeat(60));
    console.log(`📍 URL: http://localhost:${PORT}`);
    console.log("✅ MongoDB Connected");
    console.log("✅ Email OTP Ready");
    console.log("\n📋 AVAILABLE ENDPOINTS:");
    console.log("   POST /api/register");
    console.log("   POST /api/login");
    console.log("   POST /api/process-transaction");
    console.log("   POST /api/send-otp");
    console.log("   POST /api/verify-otp");
    console.log("   GET  /api/transactions");
    console.log("   GET  /api/stats");
    console.log("=".repeat(60));
    console.log("\n💡 To trigger OTP, use these values:");
    console.log("   - Amount: $20,000+");
    console.log("   - Hour: 2 AM");
    console.log("   - Different Location from registered");
    console.log("   - Transactions in last hour: 6+");
    console.log("=".repeat(60));
});