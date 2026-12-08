import { getTitanSDK } from '@titan-os/sdk';
// Partner runtime APIs do not exist in a desktop browser preview.
if (window.SmartTvA_API) {
  try {
    const sdk = getTitanSDK();
    window.COMMONS_TITAN_SDK = sdk;
    sdk.isReady.then(() => sdk.accessibility.isTTSSupported()).then(async supported => {
      if (!supported) return;
      let changed = false;
      sdk.accessibility.onTTSSettingsChange(({ enabled }) => {
        changed = true;
        const update = enabled ? sdk.accessibility.enableNativeReader() : sdk.accessibility.disableNativeReader();
        update.catch(() => {});
      });
      const { enabled } = await sdk.accessibility.getTTSSettings();
      if (enabled && !changed) await sdk.accessibility.enableNativeReader();
    }).catch(() => {});
  } catch (_) { /* Browser preview or unavailable partner bridge. */ }
}
