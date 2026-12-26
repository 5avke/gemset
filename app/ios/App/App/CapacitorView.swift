import SwiftUI
import Capacitor
import GameKit
import StoreKit

public struct CapacitorView: UIViewControllerRepresentable {
    public func makeUIViewController(context: Context) -> CAPBridgeViewController {
        GemSetBridgeViewController()
    }

    public func updateUIViewController(_ vc: CAPBridgeViewController, context: Context) {}
}

/// Registers GemSet's own native plugin with the Capacitor bridge.
class GemSetBridgeViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(GemSetNativePlugin())
    }
}

/// Game Center (daily leaderboard) and the App Store rating prompt.
/// JavaScript: Capacitor.registerPlugin('GemSetNative')
@objc(GemSetNativePlugin)
public class GemSetNativePlugin: CAPPlugin, CAPBridgedPlugin, GKGameCenterControllerDelegate {
    public let identifier = "GemSetNativePlugin"
    public let jsName = "GemSetNative"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "gcSignIn", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "gcSubmit", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "gcDaily", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "requestReview", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "gcProfile", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "gcOpen", returnType: CAPPluginReturnPromise)
    ]

    private var signInCalls: [CAPPluginCall] = []
    private var handlerSet = false

    /// Signs the player in to Game Center. Shows Apple's sign-in sheet only if needed.
    @objc func gcSignIn(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            let player = GKLocalPlayer.local
            if player.isAuthenticated {
                call.resolve(["ok": true])
                return
            }
            self.signInCalls.append(call)
            if self.handlerSet { return }
            self.handlerSet = true
            player.authenticateHandler = { [weak self] viewController, _ in
                guard let self = self else { return }
                if let viewController = viewController {
                    self.bridge?.viewController?.present(viewController, animated: true)
                    return
                }
                let ok = GKLocalPlayer.local.isAuthenticated
                let waiting = self.signInCalls
                self.signInCalls.removeAll()
                for pending in waiting { pending.resolve(["ok": ok]) }
            }
        }
    }

    /// Submits a score. For the daily leaderboard the score is the time in hundredths of a second.
    @objc func gcSubmit(_ call: CAPPluginCall) {
        let score = call.getInt("score") ?? 0
        let id = call.getString("id") ?? "gemset.daily"
        guard GKLocalPlayer.local.isAuthenticated else {
            call.resolve(["ok": false])
            return
        }
        GKLeaderboard.submitScore(score, context: 0, player: GKLocalPlayer.local, leaderboardIDs: [id]) { error in
            call.resolve(["ok": error == nil])
        }
    }

    /// Loads the top 25 of today's daily leaderboard and the player's own rank.
    @objc func gcDaily(_ call: CAPPluginCall) {
        let id = call.getString("id") ?? "gemset.daily"
        guard GKLocalPlayer.local.isAuthenticated else {
            call.resolve(["ok": false, "entries": []])
            return
        }
        GKLeaderboard.loadLeaderboards(IDs: [id]) { boards, _ in
            guard let board = boards?.first else {
                call.resolve(["ok": false, "entries": []])
                return
            }
            board.loadEntries(for: .global, timeScope: .allTime, range: NSRange(location: 1, length: 25)) { local, entries, total, error in
                let me = GKLocalPlayer.local.gamePlayerID
                let list: [[String: Any]] = (entries ?? []).map { entry in
                    ["rank": entry.rank, "name": entry.player.displayName, "score": entry.score, "me": entry.player.gamePlayerID == me]
                }
                var result: [String: Any] = ["ok": error == nil, "entries": list, "total": total]
                if let local = local {
                    result["myRank"] = local.rank
                    result["myScore"] = local.score
                }
                call.resolve(result)
            }
        }
    }

    /// The signed-in Game Center player: name and small photo (base64 PNG), used as the in-game profile.
    @objc func gcProfile(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            let p = GKLocalPlayer.local
            guard p.isAuthenticated else {
                call.resolve(["ok": false])
                return
            }
            var out: [String: Any] = ["ok": true, "name": p.displayName, "alias": p.alias, "id": p.gamePlayerID]
            p.loadPhoto(for: .small) { image, _ in
                if let data = image?.pngData() {
                    out["photo"] = "data:image/png;base64," + data.base64EncodedString()
                }
                call.resolve(out)
            }
        }
    }

    /// Opens Apple's own Game Center profile page (change name, photo, friends).
    @objc func gcOpen(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            guard GKLocalPlayer.local.isAuthenticated else {
                call.resolve(["ok": false])
                return
            }
            let vc = GKGameCenterViewController(state: .localPlayerProfile)
            vc.gameCenterDelegate = self
            self.bridge?.viewController?.present(vc, animated: true)
            call.resolve(["ok": true])
        }
    }

    public func gameCenterViewControllerDidFinish(_ gameCenterViewController: GKGameCenterViewController) {
        gameCenterViewController.dismiss(animated: true)
    }

    /// Asks Apple to show the rating prompt. Apple decides whether it actually appears (at most 3 times a year).
    @objc func requestReview(_ call: CAPPluginCall) {
        Task { @MainActor in
            if let scene = UIApplication.shared.connectedScenes
                .first(where: { $0.activationState == .foregroundActive }) as? UIWindowScene {
                AppStore.requestReview(in: scene)
            }
            call.resolve()
        }
    }
}
