import { currentCart } from 'wix-ecom-backend';
import wixEcomFrontend from 'wix-ecom-frontend';

const WIX_STORES = '215238eb-22a5-4c36-9e7b-e7c08025e04e'; // the same for every Wix store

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
});
