// Google Tag Manager. Change the container ID here to switch containers; set it to '' to turn tracking off.
const GTM_ID = 'GTM-T9QQRKFR';
window.dataLayer = window.dataLayer || [];
function gtag(){ dataLayer.push(arguments); }
// Custom events (quiz_complete, share, tab_view) are pushed to the dataLayer for GTM triggers to pick up.
window.track = (name, params) => { if (GTM_ID) dataLayer.push(Object.assign({ event: name }, params || {})); };
if (GTM_ID) {
  dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
  gtag('js', new Date());
  const s = document.createElement('script'); s.async = true;
  s.src = 'https://www.googletagmanager.com/gtm.js?id=' + GTM_ID; document.head.append(s);
}
