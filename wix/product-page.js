import { currentCart } from 'wix-ecom-backend';
import wixEcomFrontend from 'wix-ecom-frontend';

const WIX_STORES = '215238eb-22a5-4c36-9e7b-e7c08025e04e'; // the same for every Wix store

$w.onReady(() => {
  const embed = $w('#customElement1');

  // Once the new page has loaded for this score, Wix's own product details go away,
  // along with the strip around them. Products that aren't in the Google Sheet keep them.
  embed.on('score-shown', async () => {
    const product = $w('#productPage1');
    const strip = stripAround(product), embedStrip = stripAround(embed);
    try {
      await product.delete();
      if (strip && !(embedStrip && embedStrip.id === strip.id)) await strip.delete();
    } catch (error) {
      console.error(error);
    }
  });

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
});

function stripAround(element) {
  let box = element.parent;
  while (box && box.type !== '$w.ColumnStrip' && box.type !== '$w.Page') box = box.parent;
  return box && box.type === '$w.ColumnStrip' ? box : null;
}
