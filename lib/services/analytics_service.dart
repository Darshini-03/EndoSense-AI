import 'api_service.dart';
import 'storage_service.dart';

class AnalyticsService {
  // Get authentication token
  static Future<String> _getToken() async {
    final token = await StorageService.getToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    return token;
  }

  // Get EndoScore
  static Future<Map<String, dynamic>> getEndoScore({int days = 7}) async {
    final token = await _getToken();

    return await ApiService.get('/endoscore?days=$days', token: token);
  }

  // Get Health Patterns
  static Future<Map<String, dynamic>> getHealthPatterns({int days = 7}) async {
    final token = await _getToken();

    return await ApiService.get('/health-patterns?days=$days', token: token);
  }

  // Get Health Report
  static Future<Map<String, dynamic>> getHealthReport({int days = 7}) async {
    final token = await _getToken();

    return await ApiService.get('/health-report?days=$days', token: token);
  }

  // Get ML Model Status
  static Future<Map<String, dynamic>> getMlStatus() async {
    final token = await _getToken();

    return await ApiService.get('/ml-status', token: token);
  }

  // Get all analytics data together
  static Future<Map<String, dynamic>> getAllAnalytics({int days = 7}) async {
    final results = await Future.wait([
      getEndoScore(days: days),
      getHealthPatterns(days: days),
      getHealthReport(days: days),
      getMlStatus(),
    ]);

    return {
      'endoscore': results[0],
      'health_patterns': results[1],
      'health_report': results[2],
      'ml_status': results[3],
    };
  }
}
