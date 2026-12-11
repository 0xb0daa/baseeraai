import 'dart:js_interop';
import 'dart:typed_data';

import 'package:dio/browser.dart';
import 'package:dio/dio.dart';
import 'package:web/web.dart' as web;

void configureBrowserTransport(Dio dio) {
  (dio.httpClientAdapter as BrowserHttpClientAdapter).withCredentials = true;
}

void saveBrowserFile(Uint8List bytes, String filename, String type) {
  final url = web.URL.createObjectURL(
    web.Blob(<JSAny>[bytes.toJS].toJS, web.BlobPropertyBag(type: type)),
  );
  final link = web.HTMLAnchorElement()
    ..href = url
    ..download = filename;
  link.click();
  Future<void>.delayed(
    const Duration(seconds: 10),
    () => web.URL.revokeObjectURL(url),
  );
}
