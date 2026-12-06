import UIKit
import Capacitor
import UnityAds

// 젤리팝 아이폰: Unity Ads 보상형 광고 (2026-12-05 Owner: AdMob 계정 거절 → Unity Ads)
// 게임(monetize.js)에서 부른다:
//   UnityAds.initialize({ gameId, testMode })      → 바로 끝남 (초기화는 뒤에서 진행, 끝나면 광고를 미리 불러 둠)
//   UnityAds.showRewarded({ placementId })          → { result: 'completed' | 'skipped' | 'noad' }
// 광고를 못 불러오면 'noad' → 게임은 그냥 무료로 이어하게 한다.
// Unity Ads 4.x 의 기본 API(initialize/load/show + 델리게이트)를 쓴다. Podfile 에서 4.x 로 고정.
@objc(UnityAdsPlugin)
public class UnityAdsPlugin: CAPPlugin, CAPBridgedPlugin, UnityAdsInitializationDelegate, UnityAdsLoadDelegate, UnityAdsShowDelegate {
    public let identifier = "UnityAdsPlugin"
    public let jsName = "UnityAds"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "initialize", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "showRewarded", returnType: CAPPluginReturnPromise)
    ]

    private var placement = "BP_Rewarded_iOS"
    private var loaded = false
    private var loading = false
    private var pendingShow: CAPPluginCall?   // 보여 달라고 했는데 아직 불러오는 중
    private var showingCall: CAPPluginCall?   // 지금 보여 주는 광고의 결과를 기다리는 호출
    private var timeout: DispatchWorkItem?

    @objc func initialize(_ call: CAPPluginCall) {
        guard let gameId = call.getString("gameId"), !gameId.isEmpty else { call.reject("gameId 없음"); return }
        let test = call.getBool("testMode") ?? false
        if let p = call.getString("placementId"), !p.isEmpty { placement = p }
        DispatchQueue.main.async {
            if !UnityAds.isInitialized() {
                UnityAds.initialize(gameId, testMode: test, initializationDelegate: self)
            }
            call.resolve()
        }
    }

    @objc func showRewarded(_ call: CAPPluginCall) {
        if let p = call.getString("placementId"), !p.isEmpty { placement = p }
        DispatchQueue.main.async {
            if self.showingCall != nil || self.pendingShow != nil { call.resolve(["result": "noad"]); return }
            if !UnityAds.isInitialized() { call.resolve(["result": "noad"]); return }
            if self.loaded { self.present(call); return }
            // 아직 없음 → 불러오고, 8초 안에 못 오면 'noad'
            self.pendingShow = call
            self.loadAd()
            let w = DispatchWorkItem { [weak self] in
                guard let self = self, let c = self.pendingShow else { return }
                self.pendingShow = nil
                c.resolve(["result": "noad"])
            }
            self.timeout = w
            DispatchQueue.main.asyncAfter(deadline: .now() + 8, execute: w)
        }
    }

    private func loadAd() {   // CAPPlugin 에 이미 load() 가 있어 이름을 다르게
        if loading || loaded { return }
        loading = true
        UnityAds.load(placement, loadDelegate: self)
    }

    private func present(_ call: CAPPluginCall) {
        guard let vc = bridge?.viewController else { call.resolve(["result": "noad"]); return }
        loaded = false
        showingCall = call
        UnityAds.show(vc, placementId: placement, showDelegate: self)
    }

    private func finish(_ result: String) {
        let c = showingCall
        showingCall = nil
        c?.resolve(["result": result])
        loadAd()   // 다음 판을 위해 미리 불러 둔다
    }

    // MARK: 초기화
    public func initializationComplete() {
        DispatchQueue.main.async { self.loadAd() }
    }
    public func initializationFailed(_ error: UnityAdsInitializationError, withMessage message: String) {
        print("JellyPop UnityAds init failed: \(message)")
    }

    // MARK: 불러오기
    public func unityAdsAdLoaded(_ placementId: String) {
        DispatchQueue.main.async {
            self.loading = false
            self.loaded = true
            if let c = self.pendingShow {
                self.pendingShow = nil
                self.timeout?.cancel()
                self.present(c)
            }
        }
    }
    public func unityAdsAdFailed(toLoad placementId: String, withError error: UnityAdsLoadError, withMessage message: String) {
        print("JellyPop UnityAds load failed: \(message)")
        DispatchQueue.main.async {
            self.loading = false
            self.loaded = false
            if let c = self.pendingShow {
                self.pendingShow = nil
                self.timeout?.cancel()
                c.resolve(["result": "noad"])
            }
        }
    }

    // MARK: 보여 주기
    public func unityAdsShowComplete(_ placementId: String, withFinish state: UnityAdsShowCompletionState) {
        // completed = 1, skipped = 0
        DispatchQueue.main.async { self.finish(state.rawValue == 1 ? "completed" : "skipped") }
    }
    public func unityAdsShowFailed(_ placementId: String, withError error: UnityAdsShowError, withMessage message: String) {
        print("JellyPop UnityAds show failed: \(message)")
        DispatchQueue.main.async { self.finish("noad") }
    }
    public func unityAdsShowStart(_ placementId: String) {}
    public func unityAdsShowClick(_ placementId: String) {}
}

// Capacitor 가 앱 안의 플러그인(UnityAdsPlugin)을 알 수 있게 등록한다. Main.storyboard 가 이 화면을 쓴다.
class MainViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(UnityAdsPlugin())
    }
}
