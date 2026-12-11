import 'dart:typed_data';
import 'package:dio/dio.dart';

void configureBrowserTransport(Dio dio) {}

void saveBrowserFile(Uint8List bytes, String filename, String type) {
  throw UnsupportedError('Downloads require a web browser.');
}
