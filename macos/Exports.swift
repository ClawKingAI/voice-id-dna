import Cocoa
import WebKit

/// Download into a new private file first. A cancelled or failed export must
/// leave an existing file selected in the save dialog intact.
@MainActor
final class Exports: NSObject, WKDownloadDelegate {
    private struct Transfer {
        let download: WKDownload
        let file: ExportFile
    }

    private weak var window: NSWindow?
    private var transfers = [ObjectIdentifier: Transfer]()

    func manage(_ download: WKDownload, window: NSWindow) {
        self.window = window
        download.delegate = self
    }

    func download(_ download: WKDownload, willPerformHTTPRedirection response: HTTPURLResponse,
                  newRequest request: URLRequest, decisionHandler: @escaping (WKDownload.RedirectPolicy) -> Void) {
        decisionHandler(.cancel)
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        guard let window else { completionHandler(nil); return }
        let panel = NSSavePanel()
        panel.nameFieldStringValue = (suggestedFilename as NSString).lastPathComponent
        panel.canCreateDirectories = true
        panel.beginSheetModal(for: window) { [self] answer in
            guard answer == .OK, let output = panel.url, output.isFileURL else {
                completionHandler(nil)
                return
            }
            do {
                let transfer = Transfer(download: download, file: try ExportFile(output: output))
                transfers[ObjectIdentifier(download)] = transfer
                completionHandler(transfer.file.staging)
            } catch {
                completionHandler(nil)
                showError()
            }
        }
    }

    func downloadDidFinish(_ download: WKDownload) {
        guard let item = transfers.removeValue(forKey: ObjectIdentifier(download)) else { return }
        defer { item.file.clean() }
        do { try item.file.commit() } catch { showError() }
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        if let item = transfers.removeValue(forKey: ObjectIdentifier(download)) { item.file.clean() }
        if (error as NSError).code != NSURLErrorCancelled { showError() }
    }

    func cancelAll() {
        for item in transfers.values {
            item.download.cancel(nil)
            item.file.clean()
        }
        transfers.removeAll()
        window = nil
    }

    private func showError() {
        guard let window else { return }
        let alert = NSAlert()
        alert.messageText = "Export could not be saved"
        alert.informativeText = "Try a different name or a folder where you can save files."
        alert.beginSheetModal(for: window)
    }
}
