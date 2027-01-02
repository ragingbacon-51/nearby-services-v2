# Privacy Policy

**Effective date:** 29 November 2026  
**Status:** Development Prototype. This policy describes the current prototype implementation. Before deployment with real users or sensitive data, have this policy reviewed and updated by qualified privacy counsel to reflect your actual data handling, retention periods, legal basis, vendor agreements, and local data-protection requirements.

## Who operates this service

This Nearby Services prototype is operated by **Emmanuel Omondi** as a development and demonstration project. For privacy questions or data-access requests, contact **ragingbacon-51@github.com** or open an issue in the repository.

## Information the app handles

Depending on how you use the app, it may handle:

- **Account details**: username, first and last name, phone number, and password stored securely as a hash
- **Provider profile details**: service description, service location coordinates, phone-verification status, identity-verification status, and session reference
- **Booking details**: customer and provider account references, service address, job description, requested date and time, agreed price, booking status, and administrator dispute-resolution notes
- **Booking communications**: text messages between customer and provider, in-app notification content and read status, optional SMS preference and delivery status
- **Reviews**: 1–5-star rating and optional comment, displayed publicly on service listings without the reviewer's name
- **Search coordinates**: a customer's current coordinates are sent to the backend API to search for nearby services; search coordinates are not persisted in the customer's profile by the search function
- **Technical session information**: browser session and CSRF cookies on web, or authentication tokens stored in secure device storage on native apps

Provider service coordinates are stored in the provider profile. Customer coordinates sent for nearby-search queries are not written to the customer's profile; server or hosting logs may retain request metadata depending on deployment configuration. Booking participants can see each other's names and booking details. After a booking is confirmed, the customer's verified phone number is shared with the provider, and vice versa.

## Why information is used

Information is used to:
- Create and secure accounts
- Verify phone numbers and provider identity
- Maintain and display provider service listings
- Search for and match customers with nearby services
- Manage bookings and handle disputes
- Enable direct messaging between booking participants
- Display and manage public reviews
- Deliver in-app notifications and optional booking SMS updates to verified phones

## Service providers and data sharing

- **Phone verification and optional booking SMS** use eSMS Africa. Information submitted to the service, including your phone number, is handled by eSMS Africa subject to their privacy terms.
- **Provider identity verification** uses a hosted Didit flow. Documents and personal information submitted are sent directly to Didit's platform and handled according to their privacy policy.
- **Payment testing** (if M-Pesa sandbox is enabled) sends a test phone number and sandbox transaction details to Safaricom's sandbox service. This prototype does not process real payments.
- **Booking messages** are visible only to the customer and provider on that specific booking.
- **Phone numbers** (verified) become visible to both parties only after a booking is confirmed.
- **Review ratings and comments** are public on service listings. Do not include private or sensitive information in reviews.
- **Server operators** with access to the application server or database may access stored information during operation and maintenance.
- The prototype has no advertising trackers, file-upload feature, or public object-storage bucket configured. Identity documents are submitted to Didit's hosted flow and are not uploaded to this application's servers.

## Storage and security

- **Local development** uses SQLite (not suitable for production).
- **Production configuration** requires PostgreSQL or another enterprise-grade managed database; before any production deployment, update this policy to describe the actual database host, region, access controls, encryption, and retention.
- **Authentication tokens** (native): Stored securely using Expo SecureStore.
- **Web authentication**: HTTP-only session cookies with CSRF protection.
- **Encryption**: No system can guarantee perfect security. Do not use this prototype for real bookings, sensitive documents, or production data.

## Retention and deletion

The prototype has:
- No automatic data retention schedule
- No self-service account deletion feature
- No automated upload or message deletion

Account, booking, message, review, and notification data remain in the database until an operator manually removes them. To request access to, correction of, or deletion of your data, contact **ragingbacon-51@github.com**. Requests may require manual handling, and any legal retention requirements must be assessed by the operator. Data retention by eSMS Africa, Didit, or Safaricom is governed by their own privacy policies.

## Subscriptions, trials, and testimonials

The app does not currently offer:
- Paid subscriptions or freemium tiers
- Subscription cancellation flows or trial-reminder messages
- Seeded marketing testimonials or fake reviews

Public reviews are submitted by customers only after they confirm a booking is complete.

## Messages and emergency services

Booking chat is **peer-to-peer text messaging only**—not an AI assistant, crisis service, or monitored emergency channel. If you or someone else is in immediate danger, contact local emergency services or a trusted person.

## Your choices and rights

You can choose whether to provide optional provider profile details and review comments. Some account, verification, and booking information is necessary to use the corresponding features. For privacy requests, questions, or concerns, contact **ragingbacon-51@github.com**.

## Legal and regulatory compliance

This prototype is designed for demonstration and development. Before deploying with real users or handling sensitive data:

- **Data protection laws**: Confirm compliance with the Data Protection Act (Kenya), GDPR (EU), or other applicable laws.
- **Payment processing**: If enabling real payments, comply with PCI-DSS and local financial regulations.
- **Vendor agreements**: Obtain written privacy agreements with eSMS Africa, Didit, Safaricom, and your infrastructure provider.
- **User consent**: Obtain explicit, informed consent before collecting and processing personal data.
- **Data subject rights**: Implement processes to respond to access, correction, deletion, and portability requests.
- **Incident response**: Establish a data breach notification plan compliant with local requirements.
- **Legal review**: Have this policy reviewed by qualified privacy counsel before launch.

## Changes to this policy

This prototype policy may be updated at any time. Changes to a production policy require notice to users. The current prototype has no formal notification mechanism.

---

**Last updated:** 29 November 2026  
**Disclaimer:** This is a development prototype for demonstration and testing. It is not production-ready and should not be used with real user data, real payments, or sensitive information until comprehensive security, legal, and regulatory review are completed.