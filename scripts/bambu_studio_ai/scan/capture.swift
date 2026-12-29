// Object capture with macOS's own photogrammetry. Compiled on first use by scan.py.
//
//   capture check                          prints "ok" if this Mac can do it
//   capture frames <video> <folder> <n>    writes n evenly spaced frames as JPEG
//   capture model <folder> <out> <detail> <mask>
//
// Prints "progress 0.42" lines and ends with "done", or "error <text>" and exit code 1.
import AVFoundation
import Foundation
import ImageIO
import RealityKit
import UniformTypeIdentifiers

setvbuf(stdout, nil, _IOLBF, 0)

func fail(_ text: String) -> Never {
    print("error \(text)")
    exit(1)
}

func writeFrames(video: URL, folder: URL, count: Int) async throws {
    let asset = AVURLAsset(url: video)
    let length = try await asset.load(.duration).seconds
    let generator = AVAssetImageGenerator(asset: asset)
    generator.appliesPreferredTrackTransform = true
    let slack = CMTime(seconds: length / Double(count) / 3, preferredTimescale: 600)
    generator.requestedTimeToleranceBefore = slack
    generator.requestedTimeToleranceAfter = slack
    for index in 0..<count {
        let moment = CMTime(seconds: length * (Double(index) + 0.5) / Double(count), preferredTimescale: 600)
        guard let image = try? await generator.image(at: moment).image else { continue }
        let url = folder.appendingPathComponent(String(format: "frame%04d.jpg", index))
        guard let file = CGImageDestinationCreateWithURL(
            url as CFURL, UTType.jpeg.identifier as CFString, 1, nil) else { continue }
        CGImageDestinationAddImage(file, image, [kCGImageDestinationLossyCompressionQuality: 0.92] as CFDictionary)
        CGImageDestinationFinalize(file)
    }
}

func buildModel(folder: URL, output: URL, detail: String, mask: Bool) async throws {
    let details: [String: PhotogrammetrySession.Request.Detail] = [
        "preview": .preview, "reduced": .reduced, "medium": .medium, "full": .full,
    ]
    var settings = PhotogrammetrySession.Configuration()
    settings.sampleOrdering = .unordered
    settings.featureSensitivity = .high
    settings.isObjectMaskingEnabled = mask
    let session = try PhotogrammetrySession(input: folder, configuration: settings)
    try session.process(requests: [.modelFile(url: output, detail: details[detail] ?? .reduced)])
    for try await event in session.outputs {
        switch event {
        case .requestProgress(_, let share): print("progress \(share)")
        case .requestError(_, let problem): fail("\(problem)")
        case .invalidSample(let id, let reason): print("unusable \(id) \(reason)")
        case .processingComplete: return
        default: break
        }
    }
}

let arguments = CommandLine.arguments
Task {
    do {
        switch arguments.dropFirst().first {
        case "check":
            print(PhotogrammetrySession.isSupported ? "ok" : "unsupported")
        case "frames" where arguments.count == 5:
            try await writeFrames(video: URL(fileURLWithPath: arguments[2]),
                                  folder: URL(fileURLWithPath: arguments[3]), count: Int(arguments[4]) ?? 120)
            print("done")
        case "model" where arguments.count == 6:
            try await buildModel(folder: URL(fileURLWithPath: arguments[2]),
                                 output: URL(fileURLWithPath: arguments[3]),
                                 detail: arguments[4], mask: arguments[5] == "1")
            print("done")
        default:
            fail("usage: capture check | frames <video> <folder> <n> | model <folder> <out> <detail> <mask>")
        }
        exit(0)
    } catch {
        fail("\(error)")
    }
}
RunLoop.main.run()
