// Google Analytics 4. Paste your Measurement ID (looks like G-XXXXXXXXXX) between the quotes to turn it on.
const GA_ID = '';
window.dataLayer = window.dataLayer || [];
function gtag(){ dataLayer.push(arguments); }
window.track = (name, params) => { if (GA_ID) gtag('event', name, params || {}); };
if (GA_ID) {
  const s = document.createElement('script'); s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID; document.head.append(s);
  gtag('js', new Date()); gtag('config', GA_ID, { anonymize_ip: true });
}
