// ---------------------------------------------------------------------------
// EDIT THIS FILE before first use.
//
// 1. Register a Single-page application (SPA) in Microsoft Entra ID
//    (Azure portal -> App registrations -> New registration).
// 2. Paste the "Application (client) ID" below.
// 3. Add a SPA redirect URI that matches where you serve this page,
//    e.g. http://localhost:3000  (see README.md for full steps).
// 4. Under API permissions add delegated Microsoft Graph "Mail.Send".
// ---------------------------------------------------------------------------
window.APP_CONFIG = {
  // Application (client) ID from your Entra app registration.
  clientId: "PASTE-YOUR-CLIENT-ID-HERE",

  // "common"        -> work/school AND personal Microsoft accounts
  // "organizations" -> work/school only
  // "consumers"     -> personal Microsoft accounts only
  // or your specific tenant ID for single-tenant apps.
  authority: "https://login.microsoftonline.com/common",

  // Delegated Graph scopes. Mail.Send is required to send mail.
  scopes: ["User.Read", "Mail.Send"],
};
