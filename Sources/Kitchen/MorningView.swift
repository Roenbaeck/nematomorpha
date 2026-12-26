import MetalKit
import SwiftUI

struct MorningOverlay: View {
  enum Exit { case again, opening, kitchen, onward }
  let model: MorningSequence
  let captions: Bool
  let send: (MorningChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  private static let table = Album.load("Table", scene: "Review")
  private var night: Bool { model.beat == .bed || model.beat == .night }
  private var film: Bool { model.beat == .film }

  var body: some View {
    GeometryReader { geo in
      let size = geo.size
      #if os(iOS)
        let side = max(geo.safeAreaInsets.leading, geo.safeAreaInsets.trailing, size.width * 0.065)
      #else
        let side: CGFloat = 18
      #endif
      ZStack {
        if night { bedside(size) }
        if film {
          Color.clear.contentShape(Rectangle()).onTapGesture { send(.play) }
        } else {
          LookSurface(
            size: size, grasp: { _, translation, ended in
              guard model.beat == .lift else { return false }
              let rise = -Float(translation.height / size.height)
              send(.lift(rise / (model.stuck ? 0.12 : 0.32), released: ended))
              return true
            }, look: { send(.look($0)) }, touch: { xy in
              if model.strand(at: xy, aspect: Float(size.width / max(1, size.height))) { send(.trace) }
            })
        }
        Color.black.opacity(model.veil).allowsHitTesting(false)
        if model.finished {
          VStack(spacing: 14) {
            Text("CHAPTER ONE    ·    6").font(.caption.bold()).tracking(2.6).foregroundStyle(Palette.cream)
            Text("Before the splash").font(.system(size: 34, design: .serif))
            Text(model.together ? "On the wall with Elin" : "Back at the kitchen table")
              .foregroundStyle(Palette.cream)
            HStack(spacing: 16) {
              PillButton("Scene options", "ellipsis", icon: true) { options = true }
              PillButton("Go on", "chevron.right", primary: true) { leave(.onward) }
            }.padding(.top, 14)
          }
        } else {
          VStack(spacing: 8) {
            HStack(spacing: 8) {
              heading(size)
              Spacer(minLength: 4)
              SceneButtons(captions: captions, toggle: toggleCaptions) { options = true }
            }
            Spacer(minLength: 4)
            if captions { subtitle.frame(maxWidth: min(620, size.width * 0.78)) }
            if film { playback }
            else if !model.options.isEmpty {
              HStack(spacing: 9) {
                ForEach(Array(model.options.enumerated()), id: \.offset) { _, choice in
                  control(choice)
                }
              }
            }
          }
          .padding(.horizontal, side).padding(.vertical, max(12, geo.safeAreaInsets.bottom))
        }
        if options {
          SceneMenu(close: { options = false }) {
            PillButton("Start again", "arrow.counterclockwise") { leave(.again) }
            PillButton("Kitchen scene", "cup.and.saucer") { leave(.kitchen) }
            PillButton("Back to Mum’s photo", "photo") { leave(.opening) }
          }
        }
      }
      .frame(width: size.width, height: size.height).clipped()
    }
    .foregroundStyle(.white).buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium)).preferredColorScheme(.dark)
    .onChange(of: options) { _, open in hold(open) }
  }

  /// The message is already sent. Elin still has to decide what to put in her own account.
  private func bedside(_ size: CGSize) -> some View {
    let w = min(size.height * 1.15, size.width * 0.64)
    return ZStack {
      ZStack {
        Self.table.resizable().frame(width: w / 0.32, height: w * 0.6 / 0.32)
          .saturation(0.58).brightness(-0.15)
        VStack(spacing: w * 0.024) {
          Text("Maj").font(.system(size: w * 0.039, weight: .semibold))
          Divider().overlay(.white.opacity(0.18))
          VStack(alignment: .trailing, spacing: 5) {
            Text("Can we talk tomorrow when we come for the chairs?")
              .font(.system(size: w * 0.043, weight: .regular))
              .padding(.horizontal, w * 0.038).padding(.vertical, w * 0.025)
              .background(Color(red: 0.10, green: 0.34, blue: 0.55), in: RoundedRectangle(cornerRadius: w * 0.046))
            Text("Delivered").font(.system(size: w * 0.029)).foregroundStyle(.secondary)
          }.padding(.leading, w * 0.14)
        }
        .padding(.horizontal, w * 0.045)
        .frame(width: w * 1.09, height: w * 0.552)
        .background(Color(white: 0.065), in: RoundedRectangle(cornerRadius: w * 0.058))
      }
      .rotationEffect(.degrees(-2.2)).position(x: size.width * 0.5, y: size.height * 0.443)
      RadialGradient(colors: [.clear, .black.opacity(0.76)], center: .center,
                     startRadius: w * 0.35, endRadius: size.width * 0.59)
    }
  }

  @ViewBuilder private func heading(_ size: CGSize) -> some View {
    if night {
      SceneTitle(time: "FRIDAY    ·    THE COTTAGE", place: "Before bed", height: size.height)
    } else if model.beat == .sign || model.beat == .shore {
      SceneTitle(time: "SATURDAY    09:10    ·    TALLUDDSBADET", place: "The painted sun", height: size.height)
    } else if model.beat == .landing && model.elapsed > 4.2 {
      TextBar(text: "Tap the strands under the board.")
        .opacity(Double(PierCue.ease(4.2, 5.0, model.elapsed)))
    } else if model.onPhone {
      let note = model.beat == .note && !model.track.heard("thanks")
      Label(note ? "Sara   ·   Voice message" : "Elin   ·   Phone", systemImage: note ? "waveform" : "phone.fill")
        .padding(.horizontal, 18).frame(height: 44).background(Palette.coal.opacity(0.8), in: Capsule())
    } else if film {
      PillButton("Back to Maj", "chevron.left") { send(.back) }
        .disabled(model.track.talking)
      Text(stamp).monospacedDigit().shadow(radius: 3)
    }
  }

  @ViewBuilder private var subtitle: some View {
    if let line = model.track.line?.line {
      TextBar(speaker: line.who.capitalized, text: line.text)
    } else if model.playing, let caption = PierFilm.caption(at: PierFilm.time(model.frame)) {
      TextBar(text: caption)
    } else if model.track.sounds("Catches", for: 0.83) {
      TextBar(text: "[Knock. Knock.]")
    } else if model.track.sounds("Scrape", for: 1.28) {
      TextBar(text: "[A metal scrape]")
    }
  }

  private var stamp: String { String(format: "00:%02d.%02d", model.frame / 30, model.frame % 30) }
  private var playback: some View {
    HStack(spacing: 5) {
      PillButton(model.playing ? "Pause recording" : "Play recording",
                 model.playing ? "pause.fill" : "play.fill", icon: true) { send(.play) }
      PillButton("Previous frame", "chevron.left", icon: true) { send(.seek(model.frame - 1)) }
      JumpStrip(frame: model.frame, stamp: stamp) { send(.seek($0)) }
      PillButton("Next frame", "chevron.right", icon: true) { send(.seek(model.frame + 1)) }
      PillButton("Show Maj", "person.fill", primary: true) { send(.show) }
    }
    .disabled(model.track.talking).opacity(model.track.talking ? 0.54 : 1)
    .padding(.horizontal, 10).padding(.vertical, 8)
    .background(Palette.coal.opacity(0.72), in: RoundedRectangle(cornerRadius: 22))
  }

  @ViewBuilder private func control(_ choice: MorningChoice) -> some View {
    let label: (String, String) =
      switch choice {
      case .walk: ("Come with me", "figure.walk")
      case .calls: ("Call the swimmers", "phone")
      case .lake: ("Face the lake", "water.waves")
      case .pier: ("Walk out on the pier", "figure.walk")
      case .inspect: ("Look over the edge", "arrow.down.left")
      case .landing: ("Step down to the landing", "stairs")
      case .trace: ("Follow the strands", "eye")
      case .stand: ("Stand where Elin points", "shoeprints.fill")
      case .answer: ("Does that feel like an answer?", "bubble.left")
      case .pickUp: ("Answer Elin", "phone.fill")
      case .message: ("Play Sara’s message", "play.fill")
      case .kiosk: ("Go to the kiosk", "storefront")
      case .push: (model.stuck ? "Push again" : "Lift the hatch", "arrow.up")
      case .man: ("The man", "person")
      case .question: (model.progress.man ? "Walk me through last night" : "His question", "quote.bubble")
      case .hatch: ("The hatch", "sun.max")
      case .again: ("Did you lift it again?", "bubble.left")
      case .phone: ("Take out phone", "iphone")
      case .chairs: ("Take the chairs", "chair")
      case .leave: (model.together ? "Sit on the wall" : "Head home", "chevron.right")
      default: ("", "")
      }
    let help = choice == .trace && model.elapsed < 10
    PillButton(label.0, label.1, primary: choice == .push || choice == .pickUp) { send(choice) }
      .opacity(help ? 0 : 1)
      .allowsHitTesting(!help)
  }
}

private typealias MorningPlayer = ScenePlayer<MorningSequence>

@MainActor private final class MorningLoader: ObservableObject {
  @Published private(set) var player: MorningPlayer?
  @Published private(set) var error: String?
  init(entry: SceneEntry) {
    Task {
      do {
        let args = ProcessInfo.processInfo.arguments
        let silent = args.contains("--morning-test") || args.contains("--silent-test")
        let store = silent ? UserDefaults(suiteName: "MorningUITest")! : .standard
        if entry == .again || silent && !args.contains("--keep") {
          store.removeObject(forKey: MorningProgress.key)
        }
        var start = entry == .resumed ? MorningProgress.load(from: store) : nil
        if start?.stop == .end { start = nil }
        if args.contains("--morning-walk") || args.contains("--morning-calls") {
          start = .init(stop: .sign, plan: args.contains("--morning-calls") ? .calls : .walk)
        }
        let script = try Line.load("Morning/Lines.json")
        var files = try MorningSequence.sounds.mapValues { try Resources.url($0 + ".m4a") }
        for name in script.keys { files[name] = try Resources.url("Morning/\(name).m4a") }
        let sounds = try Sounds(files, looping: MorningSequence.loops)
        if silent { sounds.volume(0) }
        let model = MorningSequence(script: script, from: start ?? .init())
        let loaded = MorningPlayer(model, renderer: try PierRenderer(morning: true), sounds: sounds)
        var saved = model.progress
        if MorningProgress.load(from: store) == nil { saved.save(to: store) }
        loaded.onChange = { scene in
          guard scene.progress != saved else { return }
          saved = scene.progress
          saved.save(to: store)
        }
        player = loaded
      } catch { self.error = error.localizedDescription }
    }
  }
}

struct MorningView: View {
  @StateObject private var loader: MorningLoader
  private let leave: (MorningOverlay.Exit, MorningProgress, PierRenderer?) -> Void
  init(entry: SceneEntry, leave: @escaping (MorningOverlay.Exit, MorningProgress, PierRenderer?) -> Void) {
    _loader = StateObject(wrappedValue: MorningLoader(entry: entry))
    self.leave = leave
  }
  var body: some View {
    if let player = loader.player {
      MorningStage(player: player) {
        leave($0, player.scene.progress, player.renderer as? PierRenderer)
      }
    } else {
      ZStack {
        Color.black
        if let error = loader.error { Text(error).padding(28) } else { ProgressView().tint(Palette.cream) }
      }.foregroundStyle(.white).ignoresSafeArea()
    }
  }
}

private struct MorningStage: View {
  @ObservedObject var player: MorningPlayer
  let leave: (MorningOverlay.Exit) -> Void
  var body: some View {
    SceneFrame(player: player) {
      MorningOverlay(model: player.scene, captions: player.captioned, send: { player.perform($0) },
                     toggleCaptions: { player.captioned.toggle() }, hold: { player.held = $0 }, leave: leave)
    }
  }
}
