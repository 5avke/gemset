/* GemSet native bridge. It only runs inside the iOS app (Capacitor); the website ignores it.
   Ads: Google AdMob. Until the real IDs are filled in, Google's official test ads are used. */
(function () {
  var C = window.Capacitor;
  if (!C || !C.isNativePlatform || !C.isNativePlatform()) return;
  var P = C.Plugins;

  /* ---- GemSet's AdMob units. TEST:true shows Google test ads; set false for the App Store build ---- */
  var ADS = {
    TEST: false,
    interstitial: 'ca-app-pub-6772624712160148/4738033652', /* Between stages */
    rewarded: 'ca-app-pub-6772624712160148/3424951981'      /* Keep going */
  };

  var A = P.AdMob, ready = false, loaded = { interstitial: false, rewarded: false };

  function load(kind) {
    if (!A) return;
    var o = { adId: ADS[kind], isTesting: ADS.TEST };
    var p = kind === 'interstitial' ? A.prepareInterstitial(o) : A.prepareRewardVideoAd(o);
    p.then(function () { loaded[kind] = true; }, function () { loaded[kind] = false; setTimeout(function () { load(kind); }, 30000); });
  }

  /* Privacy order: Google's consent message (shown only where the law needs it, e.g. EU/UK),
     then Apple's tracking prompt, then start ads. The game works whatever the player picks. */
  async function startAds() {
    if (!A) return;
    try {
      var info = await A.requestConsentInfo();
      if (info && info.status === 'REQUIRED' && info.isConsentFormAvailable) await A.showConsentForm();
      try { info = await A.requestConsentInfo(); window.GemSetPrivacy = info && info.privacyOptionsRequirementStatus === 'REQUIRED'; } catch (e) {}
    } catch (e) {}
    try {
      var t = await A.trackingAuthorizationStatus();
      if (t && t.status === 'notDetermined') await A.requestTrackingAuthorization();
    } catch (e) {}
    try { await A.initialize({ initializeForTesting: ADS.TEST }); ready = true; load('interstitial'); load('rewarded'); } catch (e) {}
    /* Game Center sign-in, so daily times reach the leaderboard (Apple recommends doing this at launch) */
    try { var G = C.registerPlugin ? C.registerPlugin('GemSetNative') : P.GemSetNative; if (G) await G.gcSignIn(); } catch (e) {}
  }

  /* lets players change their ad-consent choice later (required in the EU/UK) */
  window.GemSetPrivacyForm = function () { if (A && A.showPrivacyOptionsForm) return A.showPrivacyOptionsForm().catch(function () {}); };

  window.GemSetAds = {
    /* resolves true when the player should get the reward (or may continue after an ad break) */
    show: function (kind) {
      return new Promise(function (resolve) {
        if (kind === 'interstitial') window.GemSetAds.lastShown = false;
        if (!ready || !A) { resolve(kind !== 'interstitial'); return; }
        if (kind === 'interstitial') {
          if (!loaded.interstitial) { resolve(true); return; }
          loaded.interstitial = false;
          window.GemSetAds.lastShown = true;
          var h = A.addListener('interstitialAdDismissed', function () { h.then(function (x) { x.remove(); }); load('interstitial'); resolve(true); });
          A.showInterstitial().catch(function () { window.GemSetAds.lastShown = false; h.then(function (x) { x.remove(); }); load('interstitial'); resolve(true); });
          return;
        }
        /* rewarded: daily retry and "keep going"; if no ad is available, give it anyway */
        if (!loaded.rewarded) { resolve(true); return; }
        loaded.rewarded = false;
        var earned = false;
        var r = A.addListener('onRewardedVideoAdReward', function () { earned = true; });
        var d = A.addListener('onRewardedVideoAdDismissed', function () {
          r.then(function (x) { x.remove(); }); d.then(function (x) { x.remove(); });
          load('rewarded'); resolve(earned);
        });
        A.showRewardVideoAd().catch(function () {
          r.then(function (x) { x.remove(); }); d.then(function (x) { x.remove(); });
          load('rewarded'); resolve(true);
        });
      });
    }
  };

  /* Daily reminder: ask once, after the player finishes their first daily gem. */
  window.addEventListener('gemset:daily', async function () {
    var N = P.LocalNotifications;
    if (!N) return;
    try {
      var s = await N.checkPermissions();
      if (s.display === 'prompt') s = await N.requestPermissions();
      if (s.display !== 'granted') return;
      await N.cancel({ notifications: [{ id: 1 }] }).catch(function () {});
      await N.schedule({ notifications: [{ id: 1, title: 'New daily gem', body: 'Today’s board is ready. One try!', schedule: { on: { hour: 10, minute: 0 }, allowWhileIdle: true } }] });
    } catch (e) {}
  });

  if (document.readyState === 'complete') setTimeout(startAds, 1200);
  else window.addEventListener('load', function () { setTimeout(startAds, 1200); });
})();
