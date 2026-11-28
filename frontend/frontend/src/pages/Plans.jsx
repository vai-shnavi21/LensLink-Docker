import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import API from "../services/api";
import { authHeaders, session } from "../services/auth";

const plans = [
  {
    name: "Free trial",
    price: "₹0",
    period: "to explore LensLink",
    audience: "Try the photo workflow with a small demo gallery.",
    features: ["1 demo event", "Up to 100 photos total", "Basic albums and gallery", "Limited AI selfie search", "LensLink branding", "7-day gallery retention"],
    action: "Create an account",
    featured: false,
  },
  {
    name: "Event Pass",
    price: "₹799",
    period: "per event",
    audience: "For photographers who cover events occasionally.",
    features: ["1 event", "Up to 2,000 photos", "Albums, share link and QR code", "AI selfie search for guests", "Photographer logo and watermark", "90-day gallery retention"],
    action: "Plan details",
    featured: false,
  },
  {
    name: "Creator",
    price: "₹1,499",
    period: "per month",
    audience: "For solo photographers delivering events regularly.",
    features: ["Up to 10 active events", "Up to 20,000 photos per month", "Custom logo and event branding", "Preview and download watermark controls", "Album watermark settings", "1-year gallery retention"],
    action: "Plan details",
    featured: true,
  },
  {
    name: "Studio",
    price: "₹3,999",
    period: "per month",
    audience: "For small studios working across multiple events.",
    features: ["Up to 40 active events", "Up to 100,000 photos per month", "5 team seats", "Custom branding for each event", "Reusable watermark presets", "Priority support and 1-year retention"],
    action: "Plan details",
    featured: false,
  },
];

export default function Plans() {
  const [billing, setBilling] = useState("monthly");
  const [paymentEnabled, setPaymentEnabled] = useState(false);
  const [paymentProvider, setPaymentProvider] = useState("");
  const [activePlan, setActivePlan] = useState(null);
  const [pendingPlan, setPendingPlan] = useState(null);
  const [upiCheckout, setUpiCheckout] = useState(null);
  const [scannerLoaded, setScannerLoaded] = useState(false);
  const [scannerError, setScannerError] = useState(false);
  const [transactionRef, setTransactionRef] = useState("");
  const [adminPayments, setAdminPayments] = useState(null);
  const [busyPlan, setBusyPlan] = useState("");
  const [notice, setNotice] = useState("");
  const user = session();
  const prices = billing === "annual"
    ? { Creator: "₹14,990", Studio: "₹39,990" }
    : {};

  useEffect(() => {
    API.get("/billing/config").then(({ data }) => { setPaymentEnabled(data.enabled && data.provider === "upi"); setPaymentProvider("upi"); }).catch(() => { setPaymentEnabled(false); setPaymentProvider("upi"); });
    if (user) API.get("/billing/status", { headers: authHeaders() }).then(({ data }) => { setActivePlan(data.active_plan); setPendingPlan(data.pending); }).catch(() => {});
    if (user) API.get("/billing/admin/pending", { headers: authHeaders() }).then(({ data }) => setAdminPayments(data.payments || [])).catch(() => {});
  }, [user]);

  const buyPlan = async (planKey) => {
    if (!user) return;
    setBusyPlan(planKey); setNotice("");
    try {
      const { data: checkout } = await API.post("/billing/checkout", { plan_key: planKey }, { headers: authHeaders() });
      if (checkout.type !== "upi") throw new Error("The server did not return UPI checkout.");
      setUpiCheckout(checkout);
      setScannerLoaded(false);
      setScannerError(false);
      setTransactionRef("");
      setBusyPlan("");
    } catch (error) {
      setNotice(error.response?.data?.detail || "Could not start checkout."); setBusyPlan("");
    }
  };

  const submitUpiReference = async (event) => {
    event.preventDefault();
    try {
      const { data } = await API.post("/billing/submit-upi", { billing_id: upiCheckout.billing_id, upi_transaction_ref: transactionRef.trim() }, { headers: authHeaders() });
      setNotice(data.message);
      setUpiCheckout(null);
      setTransactionRef("");
      const { data: status } = await API.get("/billing/status", { headers: authHeaders() });
      setActivePlan(status.active_plan); setPendingPlan(status.pending);
    } catch (error) { setNotice(error.response?.data?.detail || "Could not submit the UPI reference."); }
  };

  const reviewPayment = async (paymentId, approve) => {
    try {
      await API.post(`/billing/admin/${paymentId}/review`, { approve }, { headers: authHeaders() });
      setAdminPayments((current) => current.filter((payment) => payment.id !== paymentId));
      setNotice(approve ? "Payment verified and plan activated." : "Payment request rejected.");
    } catch (error) { setNotice(error.response?.data?.detail || "Could not update this payment."); }
  };

  const planKeyFor = (name) => {
    if (name === "Event Pass") return "event_pass";
    return `${name.toLowerCase()}_${billing}`;
  };

  return (
    <main className="plans-page">
      <section className="plans-hero">
        <p className="eyebrow">SIMPLE, PHOTOGRAPHER-FRIENDLY PRICING</p>
        <h1>Choose a plan that fits your events.</h1>
        <p>Start small, then scale as your galleries and photo volumes grow. Guests can always find and view their event photos for free.</p>
        <div className="billing-switch" role="group" aria-label="Billing frequency">
          <button className={billing === "monthly" ? "selected" : ""} onClick={() => setBilling("monthly")}>Monthly</button>
          <button className={billing === "annual" ? "selected" : ""} onClick={() => setBilling("annual")}>Annual <span>Save about 2 months</span></button>
        </div>
      </section>

      <section className="plan-grid" aria-label="LensLink plans">
        {plans.map((plan) => (
          <article className={`plan-card ${plan.featured ? "plan-featured" : ""}`} key={plan.name}>
            {plan.featured && <span className="plan-badge">POPULAR</span>}
            <h2>{plan.name}</h2>
            <p className="plan-audience">{plan.audience}</p>
            <div className="plan-price"><strong>{prices[plan.name] || plan.price}</strong><span>{billing === "annual" && prices[plan.name] ? "per year" : plan.period}</span></div>
            <ul>{plan.features.map((feature) => <li key={feature}><span aria-hidden="true">✓</span>{feature}</li>)}</ul>
            {plan.name === "Free trial"
              ? <Link className="plan-button" to="/signin">Start free</Link>
              : user
                ? <button className={`plan-button ${plan.featured ? "plan-button-primary" : ""}`} type="button" disabled={!paymentEnabled || busyPlan === planKeyFor(plan.name)} onClick={() => buyPlan(planKeyFor(plan.name))}>{!paymentEnabled ? "UPI not configured" : busyPlan === planKeyFor(plan.name) ? "Opening UPI checkout…" : "Pay by UPI"}</button>
                : <Link className={`plan-button ${plan.featured ? "plan-button-primary" : ""}`} to="/signin">Sign in to buy</Link>}
          </article>
        ))}
      </section>

      {activePlan && <p className="active-plan-message">Your active plan: <strong>{activePlan.plan_key.replaceAll("_", " ")}</strong>. Plan: {activePlan.status}.</p>}
      {pendingPlan && <p className="billing-notice">{pendingPlan.status === "pending_verification" ? "Your UPI transaction reference was submitted. Plan activation is pending payment review." : `Payment pending for ${pendingPlan.plan_key.replaceAll("_", " ")}.`}</p>}
      {notice && <p className="billing-notice" role="status">{notice}</p>}
      {paymentProvider === "upi" && <p className="plans-footnote">UPI payments are reviewed manually. Your plan activates after LensLink confirms the transfer. Monthly and annual plans require manual renewal; automatic recurring billing is unavailable with this setup.</p>}
      {paymentProvider !== "upi" && <p className="plans-footnote">Checkout uses UPI only. It will be available when the backend has loaded the UPI merchant settings.</p>}

      {Array.isArray(adminPayments) && <section className="upi-review-panel"><h2>UPI payment review</h2>{adminPayments.length === 0 ? <p>No payments are waiting for review.</p> : adminPayments.map((payment) => <article className="upi-review-item" key={payment.id}><div><strong>{payment.full_name} ({payment.email})</strong><span>{payment.plan_key.replaceAll("_", " ")} · ₹{(payment.amount_paise / 100).toLocaleString("en-IN")} · UTR {payment.upi_transaction_ref}</span></div><div className="action-row"><button className="primary-button" onClick={() => reviewPayment(payment.id, true)}>Verify & activate</button><button className="secondary-button" onClick={() => reviewPayment(payment.id, false)}>Reject</button></div></article>)}</section>}

      <section className="plans-faq">
        <h2>How LensLink plans work</h2>
        <div><h3>Who pays?</h3><p>The photographer, studio, or event organizer chooses a plan. Guests do not need an account or payment to browse a shared gallery or use photo search.</p></div>
        <div><h3>What if I need more photos?</h3><p>The proposal includes optional photo packs. LensLink should show usage and ask before any extra charge; overages should never be billed silently.</p></div>
        <div><h3>Can I use LensLink for one event?</h3><p>Yes. Event Pass is designed for photographers who prefer a one-time event purchase instead of a recurring subscription.</p></div>
      </section>

      {upiCheckout && <div className="upi-modal-backdrop" role="presentation"><section className="upi-modal" role="dialog" aria-modal="true" aria-labelledby="upi-checkout-title"><button className="close-button upi-close" onClick={() => setUpiCheckout(null)} aria-label="Close UPI checkout">×</button><p className="eyebrow">SCAN TO PAY WITH UPI</p><h2 id="upi-checkout-title">Pay ₹{(upiCheckout.amount / 100).toLocaleString("en-IN")}</h2><p>Pay to <strong>{upiCheckout.payee_name}</strong></p>{!scannerError && <img className="upi-payment-qr" src={upiCheckout.qr_image_url} alt="Your UPI payment scanner" onLoad={() => setScannerLoaded(true)} onError={() => setScannerError(true)} />}{scannerError ? <p className="billing-notice" role="alert">Payment scanner image not found. Add your scanner image to the frontend public folder as <strong>upi-scanner.png</strong>, then reload this page.</p> : <p className="upi-scan-hint">Scan your saved UPI scanner and enter the amount shown above.</p>}<div className="upi-vpa-row"><code>{upiCheckout.upi_vpa}</code><button type="button" className="secondary-button" onClick={() => navigator.clipboard?.writeText(upiCheckout.upi_vpa)}>Copy UPI ID</button></div><p className="muted upi-instructions">After paying, enter the UPI transaction ID / UTR from your receipt. The plan activates after the LensLink account owner verifies the transfer.</p><form onSubmit={submitUpiReference}><label>UPI transaction ID / UTR<input value={transactionRef} onChange={(e) => setTransactionRef(e.target.value)} minLength="8" maxLength="80" pattern="[A-Za-z0-9-]+" required placeholder="Enter the reference from your UPI receipt" /></label><button className="primary-button" type="submit" disabled={!scannerLoaded || scannerError}>Submit payment reference</button></form></section></div>}
    </main>
  );
}
