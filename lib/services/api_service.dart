import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiService {
  // Android emulator backend URL
  static const String baseUrl = 'http://10.0.2.2:5001';

  static const Duration timeoutDuration = Duration(seconds: 30);

  static Map<String, String> _headers({String? token}) {
    return {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
    };
  }

  // POST request
  static Future<Map<String, dynamic>> post(
    String endpoint,
    Map<String, dynamic> data, {
    String? token,
  }) async {
    try {
      final response = await http
          .post(
            Uri.parse('$baseUrl$endpoint'),
            headers: _headers(token: token),
            body: jsonEncode(data),
          )
          .timeout(timeoutDuration);

      return _handleResponse(response);
    } catch (e) {
      throw Exception('Unable to connect to the server: $e');
    }
  }

  // GET request
  static Future<Map<String, dynamic>> get(
    String endpoint, {
    String? token,
  }) async {
    try {
      final response = await http
          .get(Uri.parse('$baseUrl$endpoint'), headers: _headers(token: token))
          .timeout(timeoutDuration);

      return _handleResponse(response);
    } catch (e) {
      throw Exception('Unable to connect to the server: $e');
    }
  }

  // PUT request
  static Future<Map<String, dynamic>> put(
    String endpoint,
    Map<String, dynamic> data, {
    String? token,
  }) async {
    try {
      final response = await http
          .put(
            Uri.parse('$baseUrl$endpoint'),
            headers: _headers(token: token),
            body: jsonEncode(data),
          )
          .timeout(timeoutDuration);

      return _handleResponse(response);
    } catch (e) {
      throw Exception('Unable to connect to the server: $e');
    }
  }

  // DELETE request
  static Future<Map<String, dynamic>> delete(
    String endpoint, {
    String? token,
  }) async {
    try {
      final response = await http
          .delete(
            Uri.parse('$baseUrl$endpoint'),
            headers: _headers(token: token),
          )
          .timeout(timeoutDuration);

      return _handleResponse(response);
    } catch (e) {
      throw Exception('Unable to connect to the server: $e');
    }
  }

  // Handle API response
  static Map<String, dynamic> _handleResponse(http.Response response) {
    final dynamic decoded;

    try {
      decoded = jsonDecode(response.body);
    } catch (_) {
      throw Exception('Invalid response received from the server.');
    }

    if (decoded is! Map) {
      throw Exception('Unexpected response format from the server.');
    }

    final Map<String, dynamic> data = Map<String, dynamic>.from(decoded);

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return data;
    }

    final message =
        data['message']?.toString() ??
        data['error']?.toString() ??
        data['msg']?.toString() ??
        'Server error: ${response.statusCode}';

    final errors = data['errors'];

    if (errors is List && errors.isNotEmpty) {
      throw Exception('$message: ${errors.join('; ')}');
    }

    throw Exception(message);
  }
}
