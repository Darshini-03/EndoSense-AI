import 'package:flutter/material.dart';

import '../utils/app_theme.dart';
import 'profile_screen.dart';
import 'assessment_screen.dart';
import 'insights_screen.dart';
import 'graphics_dashboard_screen.dart';
import 'assessment_history_screen.dart';
import 'symptom_tracking_screen.dart';
import 'health_data_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _selectedIndex = 0;

  Future<void> _openPage(int index, Widget page) async {
    setState(() {
      _selectedIndex = index;
    });

    await Navigator.push(
      context,
      MaterialPageRoute(builder: (context) => page),
    );

    if (!mounted) return;

    setState(() {
      _selectedIndex = 0;
    });
  }

  Future<void> _openAssessment() async {
    await _openPage(1, const AssessmentScreen());
  }

  Future<void> _openHistory() async {
    await _openPage(5, const AssessmentHistoryScreen());
  }

  Future<void> _openInsights() async {
    await _openPage(3, const InsightsScreen());
  }

  Future<void> _openSymptomTracking() async {
    await _openPage(0, const SymptomTrackingScreen());
  }

  Future<void> _openHealthData() async {
    await _openPage(0, const HealthDataScreen());
  }

  Future<void> _onItemTapped(int index) async {
    switch (index) {
      case 0:
        setState(() {
          _selectedIndex = 0;
        });
        break;

      case 1:
        await _openAssessment();
        break;

      case 2:
        await _openPage(2, const GraphicsDashboardScreen());
        break;

      case 3:
        await _openInsights();
        break;

      case 4:
        await _openPage(4, const ProfileScreen());
        break;

      case 5:
        await _openHistory();
        break;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'EndoSense-AI',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        actions: [
          IconButton(
            onPressed: () {
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Notifications will be added later.'),
                ),
              );
            },
            icon: const Icon(Icons.notifications_none_rounded),
          ),
          const SizedBox(width: 8),
        ],
      ),

      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Hello, Welcome!',
              style: TextStyle(
                fontSize: 25,
                fontWeight: FontWeight.bold,
                color: AppTheme.textColor,
              ),
            ),

            const SizedBox(height: 8),

            const Text(
              'Take a step towards understanding your health.',
              style: TextStyle(fontSize: 14, color: Colors.grey),
            ),

            const SizedBox(height: 25),

            // Main Banner
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(22),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  colors: [Color(0xFF087F8C), Color(0xFF45B69C)],
                ),
                borderRadius: BorderRadius.circular(22),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(
                    Icons.favorite_rounded,
                    color: Colors.white,
                    size: 35,
                  ),

                  const SizedBox(height: 18),

                  const Text(
                    'Your Health,\nYour Priority!',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 24,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 10),

                  const Text(
                    'Understand your hormonal and metabolic health through intelligent preliminary screening.',
                    style: TextStyle(
                      color: Colors.white70,
                      fontSize: 14,
                      height: 1.5,
                    ),
                  ),

                  const SizedBox(height: 20),

                  ElevatedButton(
                    onPressed: _openAssessment,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.white,
                      foregroundColor: AppTheme.primaryColor,
                    ),
                    child: const Text(
                      'Explore Assessment',
                      style: TextStyle(fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 30),

            const Text(
              'Health Overview',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: AppTheme.textColor,
              ),
            ),

            const SizedBox(height: 15),

            Row(
              children: [
                Expanded(
                  child: _buildOverviewCard(
                    Icons.monitor_heart_outlined,
                    'Symptoms',
                    'Track',
                    const Color(0xFFE5F5F2),
                    onTap: _openSymptomTracking,
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: _buildOverviewCard(
                    Icons.analytics_outlined,
                    'Health Data',
                    'Monitor',
                    const Color(0xFFEAF1FF),
                    onTap: _openHealthData,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 15),

            Row(
              children: [
                Expanded(
                  child: _buildOverviewCard(
                    Icons.insights_rounded,
                    'AI Screening',
                    'Explore',
                    const Color(0xFFFFF1E5),
                    onTap: _openAssessment,
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: _buildOverviewCard(
                    Icons.history_rounded,
                    'History',
                    'View',
                    const Color(0xFFF2EAFE),
                    onTap: _openHistory,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 30),

            const Text(
              'Recent Activity',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: AppTheme.textColor,
              ),
            ),

            const SizedBox(height: 15),

            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(22),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(18),
                border: Border.fromBorderSide(
                  BorderSide(color: Colors.black12),
                ),
              ),
              child: Column(
                children: [
                  Icon(
                    Icons.history_rounded,
                    size: 45,
                    color: Colors.grey.shade400,
                  ),

                  const SizedBox(height: 12),

                  const Text(
                    'No Recent Activity',
                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                  ),

                  const SizedBox(height: 6),

                  const Text(
                    'Your completed assessments will appear here.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Colors.grey, fontSize: 13),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 20),

            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFFE5F5F2),
                borderRadius: BorderRadius.circular(14),
              ),
              child: const Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.info_outline, color: AppTheme.primaryColor),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'EndoSense-AI provides preliminary health awareness insights and is not a substitute for professional medical diagnosis.',
                      style: TextStyle(fontSize: 12, height: 1.5),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),

      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _selectedIndex,
        onTap: _onItemTapped,
        type: BottomNavigationBarType.fixed,
        selectedItemColor: AppTheme.primaryColor,
        unselectedItemColor: Colors.grey,
        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.home_rounded),
            label: 'Home',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.assignment_outlined),
            label: 'Assessment',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.dashboard_outlined),
            label: 'Dashboard',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.insights_rounded),
            label: 'Insights',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.person_outline),
            label: 'Profile',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history_rounded),
            label: 'History',
          ),
        ],
      ),
    );
  }

  Widget _buildOverviewCard(
    IconData icon,
    String title,
    String subtitle,
    Color backgroundColor, {
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(18),
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: backgroundColor,
          borderRadius: BorderRadius.circular(18),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, size: 30, color: AppTheme.primaryColor),
            const SizedBox(height: 15),
            Text(
              title,
              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
            ),
            const SizedBox(height: 5),
            Text(
              subtitle,
              style: const TextStyle(color: Colors.black54, fontSize: 12),
            ),
          ],
        ),
      ),
    );
  }
}
