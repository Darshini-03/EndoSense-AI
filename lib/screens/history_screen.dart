import 'package:flutter/material.dart';

import '../services/assessment_service.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  late Future<Map<String, dynamic>> historyFuture;

  @override
  void initState() {
    super.initState();
    historyFuture = AssessmentService.getHistory();
  }

  Future<void> refreshHistory() async {
    setState(() {
      historyFuture = AssessmentService.getHistory();
    });

    await historyFuture;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'Assessment History',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
      ),
      body: FutureBuilder<Map<String, dynamic>>(
        future: historyFuture,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          if (snapshot.hasError) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.error_outline, size: 50, color: Colors.red),
                  const SizedBox(height: 12),
                  const Text('Unable to load assessment history.'),
                  const SizedBox(height: 12),
                  ElevatedButton(
                    onPressed: refreshHistory,
                    child: const Text('Retry'),
                  ),
                ],
              ),
            );
          }

          final assessments = snapshot.data?['assessments'] as List? ?? [];

          if (assessments.isEmpty) {
            return const Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.history, size: 65, color: Colors.grey),
                  SizedBox(height: 15),
                  Text(
                    'No Assessment History',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                  ),
                  SizedBox(height: 8),
                  Text(
                    'Your completed assessments will appear here.',
                    style: TextStyle(color: Colors.grey),
                  ),
                ],
              ),
            );
          }

          return RefreshIndicator(
            onRefresh: refreshHistory,
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: assessments.length,
              itemBuilder: (context, index) {
                final assessment = assessments[index];

                final measurements =
                    assessment['measurement_data'] as Map? ?? {};

                final symptoms = assessment['symptom_data'] as Map? ?? {};

                final additional =
                    assessment['additional_information'] as Map? ?? {};

                final selectedSymptoms = symptoms.entries
                    .where((entry) => entry.value == true)
                    .map((entry) => entry.key.toString().replaceAll('_', ' '))
                    .toList();

                final date = DateTime.tryParse(
                  assessment['created_at']?.toString() ?? '',
                );

                return Card(
                  margin: const EdgeInsets.only(bottom: 16),
                  elevation: 2,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            const Icon(
                              Icons.assignment_rounded,
                              color: Color(0xFF087F8C),
                              size: 28,
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                'Assessment #${assessment['assessment_id']}',
                                style: const TextStyle(
                                  fontSize: 17,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                          ],
                        ),

                        const Divider(height: 25),

                        Text(
                          'Date: ${date == null ? 'Not available' : date.toLocal().toString().split('.').first}',
                        ),

                        const SizedBox(height: 12),

                        const Text(
                          'Measurements',
                          style: TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: 15,
                          ),
                        ),

                        const SizedBox(height: 8),

                        Text('Age: ${measurements['age'] ?? '-'} years'),
                        Text('Height: ${measurements['height_cm'] ?? '-'} cm'),
                        Text('Weight: ${measurements['weight_kg'] ?? '-'} kg'),
                        Text('Waist: ${measurements['waist_cm'] ?? '-'} cm'),

                        const SizedBox(height: 12),

                        const Text(
                          'Selected Symptoms',
                          style: TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: 15,
                          ),
                        ),

                        const SizedBox(height: 8),

                        Text(
                          selectedSymptoms.isEmpty
                              ? 'No symptoms selected'
                              : selectedSymptoms.join(', '),
                        ),

                        const SizedBox(height: 12),

                        const Text(
                          'Additional Information',
                          style: TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: 15,
                          ),
                        ),

                        const SizedBox(height: 8),

                        Text(
                          'Sleep: ${additional['sleep_hours'] ?? '-'} hours',
                        ),

                        Text('Stress: ${additional['stress_level'] ?? '-'}'),
                      ],
                    ),
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }
}
