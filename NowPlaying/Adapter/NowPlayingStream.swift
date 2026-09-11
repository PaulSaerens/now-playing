import Foundation

// Reads system-wide Now Playing info via MediaRemoteAdapter
// (https://github.com/ungive/mediaremote-adapter), which works around Apple's
// macOS 15.4+ restriction on the private MediaRemote framework by running the
// lookup inside /usr/bin/perl, a system binary entitled to use it.

struct NowPlayingInfo {
    let title: String?
    let artist: String?
    let playing: Bool?
}

private struct NowPlayingPayload: Decodable {
    let title: String?
    let artist: String?
    let playing: Bool?
}

private struct StreamEvent: Decodable {
    let type: String
    let payload: NowPlayingPayload?
}

final class NowPlayingStream {
    private var task: Process?
    private var restartWorkItem: DispatchWorkItem?
    var onUpdate: ((NowPlayingInfo) -> Void)?
    var onStopped: (() -> Void)?

    func start() {
        let resources = Bundle.main.resourceURL!
        let script = resources.appendingPathComponent("mediaremote-adapter.pl").path
        let framework = resources.appendingPathComponent("MediaRemoteAdapter.framework").path

        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/perl")
        process.arguments = [script, framework, "stream", "--no-diff", "--no-artwork", "--allow-missing-title"]

        let stdoutPipe = Pipe()
        process.standardOutput = stdoutPipe
        process.standardError = FileHandle.nullDevice

        var buffer = Data()
        stdoutPipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let chunk = handle.availableData
            guard !chunk.isEmpty else { return }
            buffer.append(chunk)
            while let newlineRange = buffer.range(of: Data([0x0A])) {
                let lineData = buffer.subdata(in: buffer.startIndex..<newlineRange.lowerBound)
                buffer.removeSubrange(buffer.startIndex..<newlineRange.upperBound)
                self?.handleLine(lineData)
            }
        }

        process.terminationHandler = { [weak self] _ in
            DispatchQueue.main.async {
                self?.onStopped?()
                self?.scheduleRestart()
            }
        }

        do {
            try process.run()
            task = process
        } catch {
            onStopped?()
        }
    }

    func stop() {
        restartWorkItem?.cancel()
        task?.terminationHandler = nil
        task?.terminate()
        task = nil
    }

    private func scheduleRestart() {
        let workItem = DispatchWorkItem { [weak self] in self?.start() }
        restartWorkItem = workItem
        DispatchQueue.main.asyncAfter(deadline: .now() + 3, execute: workItem)
    }

    private func handleLine(_ lineData: Data) {
        guard let event = try? JSONDecoder().decode(StreamEvent.self, from: lineData),
              event.type == "data" else { return }
        let payload = event.payload
        let info = NowPlayingInfo(title: payload?.title, artist: payload?.artist, playing: payload?.playing)
        DispatchQueue.main.async { [weak self] in
            self?.onUpdate?(info)
        }
    }
}
