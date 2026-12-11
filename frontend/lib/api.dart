import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'web_transport.dart';

typedef Json = Map<String, dynamic>;

Json object(dynamic value) => Map<String, dynamic>.from(value as Map);
List<Json> objects(dynamic value) => (value as List).map(object).toList();
String human(String key) => key.replaceAll('_', ' ');
String number(dynamic value, [int digits = 3]) =>
    value is num ? value.toStringAsFixed(digits) : 'Unavailable';

final apiProvider = Provider<Api>((ref) {
  final api = Api();
  ref.onDispose(api.dispose);
  return api;
});

class Api extends ChangeNotifier {
  Api({String? baseUrl}) {
    const base = String.fromEnvironment('API_BASE', defaultValue: '/api/v1');
    dio = Dio(
      BaseOptions(
        baseUrl: baseUrl ?? base,
        connectTimeout: const Duration(seconds: 15),
        receiveTimeout: const Duration(seconds: 35),
      ),
    );
    configureBrowserTransport(dio);
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          if (_token != null) {
            options.headers['Authorization'] = 'Bearer $_token';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final options = error.requestOptions;
          if (error.response?.statusCode == 401 &&
              !const {
                '/auth/login',
                '/auth/register',
                '/auth/refresh',
                '/auth/logout',
              }.contains(options.path) &&
              options.extra['retried'] != true &&
              options.data is! FormData &&
              await _renew()) {
            options.extra['retried'] = true;
            options.headers['Authorization'] = 'Bearer $_token';
            try {
              handler.resolve(await dio.fetch<dynamic>(options));
            } on DioException catch (retryError) {
              handler.next(retryError);
            }
            return;
          }
          handler.next(error);
        },
      ),
    );
  }

  late final Dio dio;
  String? _token;
  Json? user;
  bool restoring = true;
  Future<bool>? _refresh;
  bool get signedIn => user != null;

  Future<void> restore() async {
    if (await _renew()) {
      try {
        user = object(await get('/auth/me'));
      } catch (_) {
        user = null;
      }
    }
    restoring = false;
    notifyListeners();
  }

  Future<bool> _renew() =>
      _refresh ??= _refreshToken().whenComplete(() => _refresh = null);

  Future<bool> _refreshToken() async {
    try {
      _token = object(await post('/auth/refresh'))['access_token'] as String;
      return true;
    } on DioException catch (error) {
      if (error.response?.statusCode == 401) {
        _token = null;
        if (user != null) {
          user = null;
          notifyListeners();
        }
      }
      return false;
    }
  }

  Future<void> login(String email, String password) async {
    _token =
        object(
              await post('/auth/login', {'email': email, 'password': password}),
            )['access_token']
            as String;
    user = object(await get('/auth/me'));
    notifyListeners();
  }

  Future<void> logout() async {
    await post('/auth/logout');
    _token = null;
    user = null;
    notifyListeners();
  }

  Future<dynamic> get(String path, [Json? query]) async =>
      (await dio.get<dynamic>(path, queryParameters: query)).data;
  Future<dynamic> post(String path, [dynamic data]) async =>
      (await dio.post<dynamic>(path, data: data)).data;
  Future<dynamic> patch(String path, Json data) async =>
      (await dio.patch<dynamic>(path, data: data)).data;
  Future<void> delete(String path) async => dio.delete<dynamic>(path);

  Future<void> download(String path, String filename, String type) async {
    final response = await dio.get<List<int>>(
      path,
      options: Options(responseType: ResponseType.bytes),
    );
    final bytes = Uint8List.fromList(response.data!);
    saveBrowserFile(bytes, filename, type);
  }

  @override
  void dispose() {
    dio.close();
    super.dispose();
  }
}

String errorText(Object error) {
  if (error is DioException) {
    final data = error.response?.data;
    if (data is Map) {
      final message = data['detail'];
      if (message is String) return message;
      if (message is List) {
        return message.map((item) => '${(item as Map)['msg']}').join('\n');
      }
      if (message is Map) {
        return [
          message['message'],
          ...?message['errors'] as List?,
        ].whereType<String>().join('\n');
      }
    }
    return error.response == null
        ? 'Could not reach the server. Check your connection and try again.'
        : 'The server returned an error (${error.response!.statusCode}).';
  }
  return error is FormatException
      ? error.message
      : 'The action could not be completed. Try again.';
}
