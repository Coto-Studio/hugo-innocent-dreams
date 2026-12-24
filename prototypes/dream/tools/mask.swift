import Vision
import CoreImage
import Foundation
let a = CommandLine.arguments
let url = URL(fileURLWithPath: a[1])
let img = CIImage(contentsOf: url)!
let ctx = CIContext()
func save(_ b: CVPixelBuffer, _ p: String) {
  let i = CIImage(cvPixelBuffer: b)
  try! ctx.writePNGRepresentation(of: i, to: URL(fileURLWithPath: p), format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
}
let h = VNImageRequestHandler(ciImage: img)
let r = VNGeneratePersonSegmentationRequest()
r.qualityLevel = .accurate
r.outputPixelFormat = kCVPixelFormatType_OneComponent8
let f = VNGenerateForegroundInstanceMaskRequest()
try h.perform([r, f])
if let o = r.results?.first { save(o.pixelBuffer, a[2] + "/person.png"); print("person ok") }
if let o = f.results?.first {
  print("instances", o.allInstances.count)
  for i in o.allInstances {
    let m = try o.generateScaledMaskForImage(forInstances: IndexSet(integer: i), from: h)
    save(m, a[2] + "/fg\(i).png")
  }
}
