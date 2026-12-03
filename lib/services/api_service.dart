import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiService {
  static const String baseUrl = 'http://10.0.2.2:5001';
  static const Duration timeoutDuration = Duration(seconds: 20);

  static Map<String, String> get headers => {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };

  static Future<Map<String, dynamic>> post(
    String endpoint,
    Map<String, dynamic> data,
  ) async {
    final response = await http
        .post(
          Uri.parse('$baseUrl$endpoint'),
          headers: headers,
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
      if (token != null) 'Authorization': 'Bearer $token',
    };

    final response = await http
        .get(Uri.parse('$baseUrl$endpoint'), headers: requestHeaders)
        .timeout(timeoutDuration);

    return _handleResponse(response);
  }

  // PUT request for updating profile
  static Future<Map<String, dynamic>> put(
    String endpoint,
    Map<String, dynamic> data, {
    String? token,
  }) async {
    final requestHeaders = {
      ...headers,
      if (token != null) 'Authorization': 'Bearer $token',
    };

    final response = await http
        .put(
          Uri.parse('$baseUrl$endpoint'),
          headers: requestHeaders,
          body: jsonEncode(data),
        )
        .timeout(timeoutDuration);

    return _handleResponse(response);
  }

  static Map<String, dynamic> _handleResponse(http.Response response) {
    dynamic decoded;

    try {
      decoded = jsonDecode(response.body);
    } catch (_) {
      throw Exception(
        'Server returned non-JSON response. '
        'HTTP Status: ${response.statusCode}.',
      );
    }

    if (decoded is! Map<String, dynamic>) {
      throw Exception('Unexpected server response.');
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return decoded;
    }

    throw Exception(
      decoded['message'] ??
          decoded['error'] ??
          'Server error: ${response.statusCode}',
    );
  }
}
