import { currentCart } from 'wix-ecom-backend';
import wixEcomFrontend from 'wix-ecom-frontend';
import wixSeoFrontend from 'wix-seo-frontend';
import wixWindowFrontend from 'wix-window-frontend';
import wixLocationFrontend from 'wix-location-frontend';
import { fetch } from 'wix-fetch';

const WIX_STORES = '215238eb-22a5-4c36-9e7b-e7c08025e04e'; // the same for every Wix store
const SHEET = '1BKBjoczBkt8uX2Xc___e_ZFErJyj1fyj_X7VioIz3aY';

$w.onReady(() => {
  const embed = $w('#customElement1');

  embed.on('add-to-cart', async (event) => {
    try {
      await currentCart.addToCurrentCart({
        lineItems: [{
          catalogReference: { appId: WIX_STORES, catalogItemId: event.detail.productId },
          quantity: 1
        }]
      });
    } catch (error) {
      console.error(error);
      embed.setAttribute('cart', 'failed ' + Date.now());
      return;
    }
    embed.setAttribute('cart', 'added ' + Date.now());
    try {
      await wixEcomFrontend.refreshCart();
      wixEcomFrontend.openSideCart();
    } catch (error) {
      console.error(error);
    }
  });

  embed.setAttribute('cart', 'ready');

  // Search title and description, written from the sheet. This only runs while Wix
  // builds the page on its server (what search engines read), so visitors see no change.
  if (wixWindowFrontend.rendering.env === 'backend') return setSearchText();
});

async function setSearchText() {
  try {
    const slug = (wixLocationFrontend.path || []).slice(-1)[0];
    const score = (await readSheet()).find(row => row.WixSlug === slug);
    // Only scores with a "Who it's for" note; anything else keeps Wix's own text.
    if (!score || !score.WhoItsFor) return;
    // "for violin and piano" reads better in search results than "violin + piano".
    const forWhat = score.Subtitle ? ' ' + score.Subtitle.replace(/\s*·\s*/g, ', ')
      : score.Instrumentation ? ` for ${score.Instrumentation.replace(/ \+ /g, ' and ')}` : '';
    await wixSeoFrontend.setTitle(`${score.Title}${forWhat}, sheet music | Tyler Kline`);
    const text = score.WhoItsFor.replace(/\*/g, '').replace(/\s+/g, ' ').trim();
    await wixSeoFrontend.setDescription(clip(`${score.Title}${forWhat}, by composer Tyler Kline. ${text}`, 160));
  } catch (error) {
    console.error('Could not set the search text', error); // Wix's own text stays
  }
}

async function readSheet() {
  const address = `https://docs.google.com/spreadsheets/d/${SHEET}/gviz/tq?tqx=out:json&headers=1&sheet=Sheet1`;
  const text = await (await fetch(address, { method: 'get' })).text();
  const table = JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1)).table;
  return table.rows.map(row => {
    const item = {};
    table.cols.forEach((col, i) => {
      const value = row.c[i] ? row.c[i].v : null;
      item[col.label] = value === null || value === undefined ? '' : String(value).trim();
    });
    return item;
  });
}

function clip(s, max) {
  if (s.length <= max) return s;
  const cut = s.slice(0, max - 1);
  return cut.slice(0, cut.lastIndexOf(' ')).replace(/[\s,;:.\u2014-]+$/, '') + '\u2026';
}
