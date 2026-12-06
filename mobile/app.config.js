// Extends app.json with the runtime EAS Update channel header and optional
// EAS file secret path for googleServicesFile.
//
// runtimeVersion uses a fixed string so JS-only OTA updates reach every
// build on this version (bump manually when changing native modules/SDK).
module.exports = ({ config }) => ({
  ...config,
  runtimeVersion: '1.0.0',
  updates: {
    ...config.updates,
    requestHeaders: {
      'expo-channel-name': process.env.APP_CHANNEL || 'staging',
    },
  },
  android: {
    ...config.android,
    googleServicesFile:
      process.env.GOOGLE_SERVICES_JSON ?? config.android?.googleServicesFile,
  },
});
