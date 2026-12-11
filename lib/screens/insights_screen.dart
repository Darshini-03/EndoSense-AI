import 'package:flutter/material.dart';

import '../services/analytics_service.dart';

class InsightsScreen extends StatefulWidget {
  const InsightsScreen({super.key});

  @override
  State<InsightsScreen> createState() => _InsightsScreenState();
}

class _InsightsScreenState extends State<InsightsScreen> {
  int selectedDays = 7;

  late Future<Map<String, dynamic>> analyticsFuture;

  @override
  void initState() {
    super.initState();
    _loadAnalytics();
  }

  void _loadAnalytics() {
    analyticsFuture = AnalyticsService.getAllAnalytics(days: selectedDays);
  }

  void _changePeriod(int days) {
    setState(() {
      selectedDays = days;
      _loadAnalytics();
    });
  }

  Map<String, dynamic> _map(dynamic value) {
    if (value is Map<String, dynamic>) return value;
    if (value is Map) {
      return Map<String, dynamic>.from(value);
    }
    return {};
  }

  String _display(dynamic value, {String suffix = ''}) {
    if (value == null) return 'No data';
    return '$value$suffix';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'Health Insights',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        centerTitle: true,
      ),
      body: FutureBuilder<Map<String, dynamic>>(
        future: analyticsFuture,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          if (snapshot.hasError) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.cloud_off, size: 50, color: Colors.grey),
                    const SizedBox(height: 12),
                    const Text(
                      'Unable to load health insights.',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 17),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      '${snapshot.error}',
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: Colors.grey),
                    ),
                    const SizedBox(height: 16),
                    ElevatedButton(
                      onPressed: () {
                        setState(_loadAnalytics);
                      },
                      child: const Text('Retry'),
                    ),
                  ],
                ),
              ),
            );
          }

          final data = snapshot.data ?? {};

          final endoResponse = _map(data['endoscore']);
          final patternResponse = _map(data['health_patterns']);
          final reportResponse = _map(data['health_report']);
          final mlResponse = _map(data['ml_status']);

          final score = _map(endoResponse['score']);
          final patterns = _map(patternResponse['patterns']);
          final report = _map(reportResponse['report']);
          final mlStatus = _map(mlResponse['status']);

          final foodTracking = _map(patterns['food_tracking']);
          final healthMeasurements = _map(patterns['health_measurements']);

          final components = _map(score['components']);
          final profile = _map(report['profile']);
          final labReports = _map(report['lab_reports']);
          final categories = _map(mlStatus['categories']);

          final scoreValue = (score['endoscore'] as num?)?.toDouble() ?? 0;

          final healthScore =
              (components['health_tracking'] as num?)?.toDouble() ?? 0;

          final foodScore =
              (components['food_tracking'] as num?)?.toDouble() ?? 0;

          final frequentSymptoms = patterns['frequent_symptoms'] is List
              ? patterns['frequent_symptoms'] as List
              : [];

          final stressDistribution = _map(patterns['stress_distribution']);

          return RefreshIndicator(
            onRefresh: () async {
              setState(_loadAnalytics);
              await analyticsFuture;
            },
            child: ListView(
              padding: const EdgeInsets.all(18),
              children: [
                const Text(
                  'Your Health Overview',
                  style: TextStyle(fontSize: 23, fontWeight: FontWeight.bold),
                ),

                const SizedBox(height: 6),

                const Text(
                  'Understand your health tracking activity.',
                  style: TextStyle(color: Colors.grey),
                ),

                const SizedBox(height: 20),

                // Period Selector
                Row(
                  children: [
                    _periodButton(7),
                    const SizedBox(width: 10),
                    _periodButton(30),
                    const SizedBox(width: 10),
                    _periodButton(90),
                  ],
                ),

                const SizedBox(height: 24),

                // EndoScore
                _sectionTitle('Your EndoScore'),

                const SizedBox(height: 12),

                Container(
                  padding: const EdgeInsets.all(22),
                  decoration: BoxDecoration(
                    color: const Color(0xFFE5F5F2),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Column(
                    children: [
                      SizedBox(
                        height: 145,
                        width: 145,
                        child: Stack(
                          alignment: Alignment.center,
                          children: [
                            SizedBox(
                              height: 135,
                              width: 135,
                              child: CircularProgressIndicator(
                                value: (scoreValue / 100).clamp(0.0, 1.0),
                                strokeWidth: 12,
                                backgroundColor: Colors.white,
                                valueColor: const AlwaysStoppedAnimation(
                                  Color(0xFF087F8C),
                                ),
                              ),
                            ),
                            Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(
                                  score['endoscore']?.toString() ?? '--',
                                  style: const TextStyle(
                                    fontSize: 34,
                                    fontWeight: FontWeight.bold,
                                    color: Color(0xFF087F8C),
                                  ),
                                ),
                                const Text(
                                  'out of 100',
                                  style: TextStyle(color: Colors.grey),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(height: 15),

                      Text(
                        score['status']?.toString() ?? 'No tracking data',
                        style: const TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.bold,
                        ),
                      ),

                      const SizedBox(height: 8),

                      const Text(
                        'This score measures tracking consistency, '
                        'not hormonal health or disease risk.',
                        textAlign: TextAlign.center,
                        style: TextStyle(fontSize: 12, color: Colors.black54),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 25),

                // Tracking Components
                _sectionTitle('Tracking Progress'),

                const SizedBox(height: 12),

                _progressCard(
                  'Health Tracking',
                  healthScore,
                  Icons.favorite_outline,
                ),

                _progressCard(
                  'Food Tracking',
                  foodScore,
                  Icons.restaurant_outlined,
                ),

                const SizedBox(height: 25),

                // Health Statistics
                _sectionTitle('Health Statistics'),

                const SizedBox(height: 12),

                Row(
                  children: [
                    Expanded(
                      child: _statCard(
                        'Days Logged',
                        _display(patterns['days_logged']),
                        Icons.calendar_month,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _statCard(
                        'Average Sleep',
                        _display(
                          patterns['average_sleep_hours'],
                          suffix: ' hrs',
                        ),
                        Icons.bedtime_outlined,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 12),

                Row(
                  children: [
                    Expanded(
                      child: _statCard(
                        'Water Intake',
                        _display(
                          patterns['average_water_intake_ml'],
                          suffix: ' ml',
                        ),
                        Icons.water_drop_outlined,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _statCard(
                        'Exercise',
                        _display(
                          patterns['average_exercise_minutes'],
                          suffix: ' min',
                        ),
                        Icons.directions_run,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 25),

                // Health Measurements
                _sectionTitle('Health Measurements'),

                const SizedBox(height: 12),

                _infoCard(
                  Icons.monitor_weight_outlined,
                  'Average Weight',
                  _display(
                    healthMeasurements['average_weight_kg'],
                    suffix: ' kg',
                  ),
                ),

                _infoCard(
                  Icons.favorite_outline,
                  'Average Blood Pressure',
                  healthMeasurements['average_systolic_bp'] != null &&
                          healthMeasurements['average_diastolic_bp'] != null
                      ? '${healthMeasurements['average_systolic_bp']}/'
                            '${healthMeasurements['average_diastolic_bp']} mmHg'
                      : 'No data',
                ),

                _infoCard(
                  Icons.water_drop_outlined,
                  'Average Blood Glucose',
                  _display(
                    healthMeasurements['average_glucose_mg_dl'],
                    suffix: ' mg/dL',
                  ),
                ),

                _infoCard(
                  Icons.monitor_heart_outlined,
                  'Average Heart Rate',
                  _display(
                    healthMeasurements['average_heart_rate_bpm'],
                    suffix: ' bpm',
                  ),
                ),

                _infoCard(
                  Icons.analytics_outlined,
                  'Total Measurement Records',
                  _display(healthMeasurements['total_records']),
                ),

                const SizedBox(height: 25),

                // Food Tracking
                _sectionTitle('Food Tracking'),

                const SizedBox(height: 12),

                _infoCard(
                  Icons.restaurant,
                  'Total Meals Logged',
                  _display(foodTracking['total_meals_logged']),
                ),

                _infoCard(
                  Icons.calendar_today,
                  'Food Tracking Days',
                  _display(foodTracking['days_logged']),
                ),

                _infoCard(
                  Icons.fastfood_outlined,
                  'Meal Distribution',
                  foodTracking['meal_distribution']?.toString() ?? 'No data',
                ),

                const SizedBox(height: 25),

                // Symptoms
                _sectionTitle('Frequent Symptoms'),

                const SizedBox(height: 12),

                _infoCard(
                  Icons.medical_information_outlined,
                  'Total Symptom Entries',
                  _display(patterns['total_symptom_entries']),
                ),

                if (frequentSymptoms.isEmpty)
                  _emptyCard('No symptoms recorded.')
                else
                  ...frequentSymptoms.map((item) {
                    final symptom = _map(item);

                    return _infoCard(
                      Icons.health_and_safety_outlined,
                      symptom['symptom']?.toString() ?? 'Symptom',
                      '${symptom['days'] ?? 0} days',
                    );
                  }),

                const SizedBox(height: 25),

                // Stress
                _sectionTitle('Stress Distribution'),

                const SizedBox(height: 12),

                if (stressDistribution.isEmpty)
                  _emptyCard('No stress data recorded.')
                else
                  ...stressDistribution.entries.map((entry) {
                    return _infoCard(
                      Icons.psychology_outlined,
                      entry.key.toString(),
                      entry.value.toString(),
                    );
                  }),

                const SizedBox(height: 25),

                // Health Report
                _sectionTitle('Health Report'),

                const SizedBox(height: 12),

                _infoCard(
                  Icons.assignment_outlined,
                  'Total Assessments',
                  _display(report['total_assessments']),
                ),

                _infoCard(
                  Icons.science_outlined,
                  'Total Lab Reports',
                  _display(labReports['total']),
                ),

                _infoCard(
                  Icons.pending_actions,
                  'Pending Lab Reviews',
                  _display(labReports['pending_review']),
                ),

                _infoCard(
                  Icons.notifications_active_outlined,
                  'Unread Alerts',
                  _display(report['unread_alerts']),
                ),

                _infoCard(
                  Icons.person_outline,
                  'Profile Age',
                  _display(profile['age']),
                ),

                const SizedBox(height: 25),

                // ML Status
                _sectionTitle('AI Model Status'),

                const SizedBox(height: 12),

                _infoCard(
                  Icons.smart_toy_outlined,
                  'ML Connection',
                  mlStatus['ml_connected'] == true
                      ? 'Connected'
                      : 'Not Connected',
                ),

                _infoCard(
                  Icons.memory,
                  'Model Version',
                  mlStatus['model_version']?.toString() ?? 'Unknown',
                ),

                ...categories.entries.map((entry) {
                  return _infoCard(
                    Icons.circle,
                    entry.key.toString().toUpperCase(),
                    entry.value.toString().replaceAll('_', ' '),
                  );
                }),

                const SizedBox(height: 20),

                // Disclaimer
                Container(
                  padding: const EdgeInsets.all(15),
                  decoration: BoxDecoration(
                    color: const Color(0xFFFFF3E0),
                    borderRadius: BorderRadius.circular(15),
                  ),
                  child: const Text(
                    'Disclaimer: These insights summarize recorded '
                    'information and are not a medical diagnosis. '
                    'EndoScore represents tracking completeness, '
                    'not disease risk. ML outputs are educational '
                    'and are not clinically validated.',
                    style: TextStyle(fontSize: 12, height: 1.5),
                  ),
                ),

                const SizedBox(height: 25),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _periodButton(int days) {
    final selected = selectedDays == days;

    return Expanded(
      child: ElevatedButton(
        onPressed: () => _changePeriod(days),
        style: ElevatedButton.styleFrom(
          backgroundColor: selected
              ? const Color(0xFF087F8C)
              : Colors.grey.shade200,
          foregroundColor: selected ? Colors.white : Colors.black87,
          elevation: 0,
        ),
        child: Text('${days}D'),
      ),
    );
  }

  Widget _sectionTitle(String title) {
    return Text(
      title,
      style: const TextStyle(fontSize: 19, fontWeight: FontWeight.bold),
    );
  }

  Widget _progressCard(String title, double value, IconData icon) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                Icon(icon, color: const Color(0xFF087F8C)),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    title,
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                ),
                Text('${value.toStringAsFixed(1)} / 100'),
              ],
            ),
            const SizedBox(height: 12),
            LinearProgressIndicator(
              value: (value / 100).clamp(0.0, 1.0),
              minHeight: 8,
              backgroundColor: Colors.grey.shade200,
              color: const Color(0xFF087F8C),
              borderRadius: BorderRadius.circular(10),
            ),
          ],
        ),
      ),
    );
  }

  Widget _statCard(String title, String value, IconData icon) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFFF1F7F7),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: const Color(0xFF087F8C), size: 27),
          const SizedBox(height: 12),
          Text(
            value,
            style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 5),
          Text(title, style: const TextStyle(fontSize: 12, color: Colors.grey)),
        ],
      ),
    );
  }

  Widget _infoCard(IconData icon, String title, String value) {
    return Card(
      margin: const EdgeInsets.only(bottom: 9),
      child: ListTile(
        leading: Icon(icon, color: const Color(0xFF087F8C)),
        title: Text(title),
        trailing: Text(
          value,
          style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 12),
          textAlign: TextAlign.end,
        ),
      ),
    );
  }

  Widget _emptyCard(String message) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Colors.grey.shade100,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Text(
        message,
        textAlign: TextAlign.center,
        style: const TextStyle(color: Colors.grey),
      ),
    );
  }
}
