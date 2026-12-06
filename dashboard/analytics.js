// Google tag for the "cambridge-council-votes" Analytics property (G-Z7QB1X2M1B).
// Change the ID here to switch; set it to '' to turn tracking off.
const TAG_ID = 'GTM-T9QQRKFR';
window.dataLayer = window.dataLayer || [];
function gtag(){ dataLayer.push(arguments); }
// Custom events sent to Analytics: quiz_complete, share, tab_view.
window.track = (name, params) => { if (TAG_ID) gtag('event', name, params || {}); };
if (TAG_ID) {
  const s = document.createElement('script'); s.async = true;
  s.src = 'https://www.googletagmanager.com/gtm.js?id=' + TAG_ID; document.head.append(s);
  gtag('js', new Date());
}
