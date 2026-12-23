// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "Nematomorpha",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [
        .library(name: "Kitchen", targets: ["Kitchen"]),
        .executable(name: "KitchenPreview", targets: ["KitchenPreview"])
    ],
    targets: [
        .target(name: "Kitchen", resources: [.copy("Stage")]),
        .executableTarget(name: "KitchenPreview", dependencies: ["Kitchen"]),
        .testTarget(name: "KitchenTests", dependencies: ["Kitchen"])
    ]
)
