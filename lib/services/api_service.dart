import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiService {
  static const String baseUrl = 'http://127.0.0.1:5001';
  static const Duration timeoutDuration = Duration(seconds: 20);

  static Map<String, String> get headers => {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };

  static Future<Map<String, dynamic>> post(
    String endpoint,
    Map<String, dynamic> data, {
    String? token,
  }) async {
    final requestHeaders = {
      ...headers,
      if (token != null && token.isNotEmpty)
        'Authorization': 'Bearer $token',
    };

    final response = await http
        .post(
          Uri.parse('$baseUrl$endpoint'),
          headers: requestHeaders,
          body: jsonEncode(data),
        )
        .timeout(timeoutDuration);

    return _handleResponse(response);
  }

  static Future<Map<String, dynamic>> get(
    String endpoint, {
    String? token,
  }) async {
    final requestHeaders = {
      ...headers,
      if (token != null && token.isNotEmpty)
        'Authorization': 'Bearer $token',
    };

    final response = await http
        .get(
          Uri.parse('$baseUrl$endpoint'),
          headers: requestHeaders,
        )
        .timeout(timeoutDuration);

    return _handleResponse(response);
  }

  static Map<String, dynamic> _handleResponse(http.Response response) {
    final dynamic decoded;

    try {
      decoded = jsonDecode(response.body);
    } catch (_) {
      throw Exception('Invalid response received from server');
    }

    if (decoded is! Map<String, dynamic>) {
      throw Exception('Unexpected server response');
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return decoded;
    }

    final message = decoded['message']?.toString() ??
        decoded['error']?.toString() ??
        'Server error: ${response.statusCode}';

    final errors = decoded['errors'];

    if (errors is List && errors.isNotEmpty) {
      throw Exception('$message: ${errors.join('; ')}');
    }

    throw Exception(message);
  }
}
