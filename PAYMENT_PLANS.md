# LensLink Payment Plans (Proposed)

**Status:** Product and pricing proposal for discussion. Prices below are initial India-focused estimates, not validated unit economics or a launch commitment. Amounts are in INR and exclude applicable taxes.

## Product and customer

LensLink helps event photographers and organizers upload event photos, organize them into albums, share galleries by link or QR code, and let guests find photos with a selfie. The paying customer is the photographer, studio, or event organizer. Guests should not need an account or payment to browse a shared event or find their own photos.

## Pricing approach

Offer both pay-per-event and recurring subscriptions. Occasional photographers can pay only when they deliver an event; professionals can pay monthly for multiple events. Set included photo limits because image storage, delivery, and face matching create variable costs. Make extra event capacity a clear add-on. Offer annual billing at roughly two months free after the monthly price and limits are validated.

## Proposed plans

| Feature | Free / Trial | Event Pass | Creator | Studio |
|---|---:|---:|---:|---:|
| Suggested price | ₹0 | ₹799 / event | ₹1,499 / month | ₹3,999 / month |
| Best for | Trying LensLink | Occasional events | Solo working photographer | Small studio or team |
| Events | 1 active demo event | 1 event | 10 active events / month | 40 active events / month |
| Photos processed | 100 total | 2,000 / event | 20,000 / month | 100,000 / month |
| Albums and guest gallery | Basic | Included | Included | Included |
| QR code and share link | Preview/demo | Included | Included | Included |
| AI selfie search | Limited demo | Included | Included | Included |
| Guest access | Browse and test | Free, no login | Free, no login | Free, no login |
| Downloads | Watermarked previews | Watermarked previews; photographer can enable clean downloads | Configurable preview and download watermark | Configurable preview and download watermark |
| Branding | LensLink branding | Photographer name/logo | Custom logo and event branding | Custom branding per event; studio branding |
| Watermark controls | Basic text | Text or logo, position and opacity | Multiple logos, preview/download controls, album settings | All Creator controls and reusable presets |
| Team seats | 1 | 1 | 1 | 5 |
| Gallery retention | 7 days | 90 days | 1 year | 1 year; extension add-on |
| Support | Help center | Standard | Priority email | Priority support |

### Suggested add-ons

- Extra 1,000 photos for an event: ₹199–₹299.
- Gallery retention extension (additional 6 months): ₹299 per event.
- Additional Studio seat: ₹499 per month.
- Custom domain and fully white-labeled guest gallery: reserve for Studio or a separately priced add-on after implementation.

The add-on price bands are hypotheses. Adjust them after measuring image processing, storage, bandwidth, and support costs.

## Plan behavior and rules

1. **Free is a product trial, not a permanent production tier.** It demonstrates upload, one sample gallery, QR sharing, and AI search within a small fixed photo allowance. The 100-photo allowance can be reset only through a defined trial policy.
2. **Event Pass is one-time access.** It unlocks one event and its included processing allowance. If the event exceeds the cap, offer a paid pack or upgrade before additional processing begins.
3. **Subscriptions renew monthly.** Include the stated number of events and processed photos in each billing period. Do not silently charge overages; let the owner buy an add-on or upgrade.
4. **Guests remain free.** Do not charge guests for face search, browsing, or organizer-enabled downloads. This keeps QR sharing easy at the event.
5. **Do not promise unlimited storage or retention** until the actual storage and delivery cost is known. State the event's deletion/expiry date in the owner dashboard and guest gallery.
6. **Watermarks protect previews.** Clean download behavior must be an explicit event setting and must respect the photographer's rights. Plan entitlements can expose controls, but must not imply that payment processing or automated watermark removal already exists.
7. **Over-limit behavior should be predictable.** Show current usage and remaining capacity. Pause new indexing at the limit, preserve existing galleries, and present add-on/upgrade options.
8. **Annual option:** offer Creator at ₹14,990/year and Studio at ₹39,990/year only after the monthly offers and service costs are tested.

## Why this structure fits LensLink

- The event-based option fits wedding and event work that comes in bursts and avoids forcing occasional users into a subscription.
- Monthly tiers fit studios that run many events and value repeatable branding and team access.
- Photo processing allowances align price with the AI and image-delivery workload described in the project.
- Free guest access preserves the low-friction QR and link-sharing experience that makes the product useful.
- Watermark and branding upgrades map to capabilities already described in the README and interface, while team seats, retention controls, billing, and custom domains are future plan-gated capabilities.

## Market reference (checked 19 October 2026)

- [Pixieset Client Gallery pricing](https://pixieset.com/pricing/) uses monthly tiers differentiated by storage, branding, and delivery features; its listed plans range from Free to paid tiers, with storage increasing by plan.
- [SpotMyPhotos Go](https://www.spotmyphotos.com/spotmyphotos-go/) offers pay-per-event pricing with a photo cap and paid additional photo packs. Its broader professional offerings use recurring plans and monthly photo allowances ([SpotMyPhotos pricing](https://www.spotmyphotos.com/pricing/)).

These are useful packaging references, not direct price equivalents: LensLink's costs, target market, and feature maturity differ. Recheck competitor pricing before launch.

## Payment integration status

The app supports Razorpay checkout when provider credentials are configured, and direct UPI when `UPI_VPA`, `UPI_PAYEE_NAME`, and `PAYMENT_ADMIN_EMAIL` are configured. Direct UPI displays the merchant's static scanner image from `frontend/frontend/public/upi-scanner.png`; it does not generate or substitute another QR. Customers enter the plan amount shown at checkout and submit a transaction reference. The designated LensLink account manually verifies the transfer before activating the plan. This does not automatically confirm settlement or renew monthly/annual plans.

Razorpay is the automated option: the backend creates Razorpay orders or subscriptions, verifies checkout signatures, confirms captured one-time payments with Razorpay, and updates subscription status from signed webhooks.

The integration does not enforce photo/event quotas, apply gallery expiry, process refunds, or provide a subscription management/cancellation screen yet. Event Pass is recorded as an account purchase and is not yet bound to a specific event. Do not advertise those entitlements as enforced until those controls are implemented.

For manual UPI, set the merchant VPA, matching payee name, and a LensLink reviewer account email in the backend environment. Review every payment against the merchant's UPI statement before approval. For Razorpay, configure API keys, create the four recurring plans in the Razorpay Dashboard with amounts and INR cadence matching this proposal, enter their plan IDs, configure `/billing/webhook`, and test a full payment and renewal in Test Mode. Use the webhook events `subscription.activated`, `subscription.charged`, `subscription.cancelled`, `subscription.halted`, `subscription.paused`, `subscription.resumed`, and `order.paid`.

## Before full product launch

- Measure average and high-percentile storage, face-indexing time, bandwidth, and hosting cost per 1,000 photos and per event.
- Interview photographers about event frequency, photo volume, expected gallery retention, and willingness to pay.
- Define taxes, invoices, refunds, failed renewals, subscription cancellation, and grace periods.
- Implement server-side plan entitlements and usage accounting. Hiding a feature in the frontend alone is not enforcement.
- Add event expiry/retention behavior, purchase/upgrade screens, and clear over-limit states.
- Revisit limits and prices after a small pilot; target gross margin should include hosting, image storage/delivery, payment fees, and support.
