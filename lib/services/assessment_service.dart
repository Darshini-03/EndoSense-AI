import 'api_service.dart';
import 'storage_service.dart';

class AssessmentService {
  // Submit a new assessment
  static Future<Map<String, dynamic>> submitAssessment({
    required Map<String, dynamic> symptoms,
    required Map<String, dynamic> measurements,
    required Map<String, dynamic> additionalInformation,
  }) async {
    final token = await StorageService.getToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    return await ApiService.post('/assessments', {
      'symptom_data': symptoms,
      'measurement_data': measurements,
      'additional_information': additionalInformation,
    }, token: token);
  }

  // Retrieve all assessment records
  static Future<Map<String, dynamic>> getHistory() async {
    final token = await StorageService.getToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    return await ApiService.get('/assessments', token: token);
  }

  // Retrieve one assessment using its ID
  static Future<Map<String, dynamic>> getAssessment(int assessmentId) async {
    final token = await StorageService.getToken();

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    return await ApiService.get('/assessments/$assessmentId', token: token);
  }
}
