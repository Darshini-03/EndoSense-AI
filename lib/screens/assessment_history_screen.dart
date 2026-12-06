
import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../services/storage_service.dart';

class AssessmentHistoryScreen extends StatefulWidget {
  const AssessmentHistoryScreen({super.key});

  @override
  State<AssessmentHistoryScreen> createState() =>
      _AssessmentHistoryScreenState();
}

class _AssessmentHistoryScreenState
    extends State<AssessmentHistoryScreen> {
  bool isLoading = true;
  String? errorMessage;

  List<Map<String, dynamic>> assessments = [];

  @override
  void initState() {
    super.initState();
    loadAssessmentHistory();
  }

  Future<void> loadAssessmentHistory() async {
    setState(() {
      isLoading = true;
      errorMessage = null;
    });

    try {
      final token = await StorageService.getToken();

      if (token == null || token.isEmpty) {
        throw Exception('Please log in to view assessment history.');
      }

      final response = await ApiService.get(
        '/assessments',
        token: token,
      );

      final data = response['assessments'];

      if (data is! List) {
        throw Exception('Invalid assessment history response.');
      }

      if (!mounted) return;

      setState(() {
        assessments = data
            .whereType<Map>()
            .map((item) => Map<String, dynamic>.from(item))
            .toList();
        isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        errorMessage = e.toString();
        isLoading = false;
      });
    }
  }

  String formatDate(dynamic value) {
    if (value == null) return 'Date unavailable';

    final date = DateTime.tryParse(value.toString());

    if (date == null) return 'Date unavailable';

    final localDate = date.toLocal();

    return '${localDate.day.toString().padLeft(2, '0')}/'
        '${localDate.month.toString().padLeft(2, '0')}/'
        '${localDate.year}  '
        '${localDate.hour.toString().padLeft(2, '0')}:'
        '${localDate.minute.toString().padLeft(2, '0')}';
  }

  Widget buildAssessmentCard(Map<String, dynamic> assessment) {
    final symptoms =
        assessment['symptom_data'] as Map? ?? {};

    final bodyAreas = symptoms['body_areas'] as Map? ?? {};

    final measurements =
        assessment['measurement_data'] as Map? ?? {};

    final id = assessment['assessment_id'] ?? 'N/A';

    return Card(
      margin: const EdgeInsets.only(bottom: 16),
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Assessment #$id',
                  style: const TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: Colors.teal,
                  ),
                ),
                const Icon(
                  Icons.health_and_safety,
                  color: Colors.teal,
                ),
              ],
            ),

            const SizedBox(height: 8),

            Text(
              'Date: ${formatDate(assessment['created_at'])}',
              style: const TextStyle(color: Colors.grey),
            ),

            const Divider(height: 24),

            const Text(
              'Body Symptoms',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 8),

            if (bodyAreas.isEmpty)
              const Text('No body symptoms recorded.')
            else
              ...bodyAreas.entries.map((entry) {
                final selected = entry.value;

                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        entry.key.toString(),
                        style: const TextStyle(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      Text(
                        selected is List
                            ? selected.join(', ')
                            : selected.toString(),
                      ),
                    ],
                  ),
                );
              }),

            const Divider(height: 24),

            const Text(
              'Personal Measurements',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 8),

            Text('Age: ${measurements['age'] ?? 'N/A'} years'),
            Text('Height: ${measurements['height_cm'] ?? 'N/A'} cm'),
            Text('Weight: ${measurements['weight_kg'] ?? 'N/A'} kg'),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Assessment History'),
        backgroundColor: Colors.teal,
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            onPressed: isLoading ? null : loadAssessmentHistory,
            icon: const Icon(Icons.refresh),
            tooltip: 'Refresh history',
          ),
        ],
      ),
      body: isLoading
          ? const Center(
              child: CircularProgressIndicator(
                color: Colors.teal,
              ),
            )
          : errorMessage != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.error_outline,
                          color: Colors.red,
                          size: 45,
                        ),
                        const SizedBox(height: 12),
                        Text(
                          errorMessage!,
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 16),
                        ElevatedButton(
                          onPressed: loadAssessmentHistory,
                          child: const Text('Try Again'),
                        ),
                      ],
                    ),
                  ),
                )
              : assessments.isEmpty
                  ? Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(
                            Icons.history,
                            size: 65,
                            color: Colors.grey,
                          ),
                          const SizedBox(height: 12),
                          const Text(
                            'No Assessment History Found',
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          const SizedBox(height: 8),
                          const Text(
                            'Your submitted assessments will appear here.',
                            textAlign: TextAlign.center,
                          ),
                          const SizedBox(height: 16),
                          ElevatedButton(
                            onPressed: loadAssessmentHistory,
                            child: const Text('Refresh'),
                          ),
                        ],
                      ),
                    )
                  : RefreshIndicator(
                      onRefresh: loadAssessmentHistory,
                      child: ListView.builder(
                        padding: const EdgeInsets.all(16),
                        itemCount: assessments.length,
                        itemBuilder: (context, index) {
                          return buildAssessmentCard(
                            assessments[index],
                          );
                        },
                      ),
                    ),
    );
  }
}
