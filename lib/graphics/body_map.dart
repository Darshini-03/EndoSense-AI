import 'package:flutter/material.dart';

class BodyMap extends StatefulWidget {
  final ValueChanged<String>? onAreaSelected;

  const BodyMap({
    super.key,
    this.onAreaSelected,
  });

  @override
  State<BodyMap> createState() => _BodyMapState();
}

class _BodyMapState extends State<BodyMap> {
  String selectedArea = 'None';

  final List<String> bodyAreas = [
    'Head',
    'Chest',
    'Abdomen',
    'Left Arm',
    'Right Arm',
    'Left Leg',
    'Right Leg',
  ];

  void _selectArea(String area) {
    setState(() {
      selectedArea = area;
    });

    widget.onAreaSelected?.call(area);
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const Text(
          'Select the area where you feel discomfort',
          style: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 16),

        SizedBox(
          height: 380,
          width: double.infinity,
          child: CustomPaint(
            painter: BodyMapPainter(selectedArea),
            child: LayoutBuilder(
              builder: (context, constraints) {
                return Stack(
                  children: [
                    _areaButton('Head', constraints.maxWidth / 2, 0, 35),
                    _areaButton('Chest', constraints.maxWidth / 2, 0, 125),
                    _areaButton('Abdomen', constraints.maxWidth / 2, 0, 190),
                    _areaButton('Left Arm', constraints.maxWidth / 2, -75, 180),
                    _areaButton('Right Arm', constraints.maxWidth / 2, 75, 180),
                    _areaButton('Left Leg', constraints.maxWidth / 2, -30, 300),
                    _areaButton('Right Leg', constraints.maxWidth / 2, 30, 300),
                  ],
                );
              },
            ),
          ),
        ),

        const SizedBox(height: 16),

        Text(
          'Selected Area: $selectedArea',
          style: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.bold,
            color: Colors.teal,
          ),
        ),

        const SizedBox(height: 12),

        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: bodyAreas.map((area) {
            return ChoiceChip(
              label: Text(area),
              selected: selectedArea == area,
              onSelected: (_) {
                _selectArea(area);
              },
            );
          }).toList(),
        ),
      ],
    );
  }

  Widget _areaButton(String area, double center, double x, double y) {
    return Positioned(
      left: center + x - 15,
      top: y - 15,
      child: GestureDetector(
        onTap: () {
          _selectArea(area);
        },
        child: Icon(
          Icons.location_on,
          size: 30,
          color: selectedArea == area ? Colors.red : Colors.teal,
        ),
      ),
    );
  }
}

class BodyMapPainter extends CustomPainter {
  final String selectedArea;

  BodyMapPainter(this.selectedArea);

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.teal.shade100
      ..style = PaintingStyle.fill;

    final outline = Paint()
      ..color = Colors.teal
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2;

    final center = size.width / 2;

    // Head
    canvas.drawCircle(Offset(center, 35), 27, paint);
    canvas.drawCircle(Offset(center, 35), 27, outline);

    // Body
    final body = RRect.fromRectAndRadius(
      Rect.fromCenter(
        center: Offset(center, 160),
        width: 95,
        height: 175,
      ),
      const Radius.circular(35),
    );

    canvas.drawRRect(body, paint);
    canvas.drawRRect(body, outline);

    // Arms
    final armPaint = Paint()
      ..color = Colors.teal
      ..style = PaintingStyle.stroke
      ..strokeWidth = 20
      ..strokeCap = StrokeCap.round;

    canvas.drawLine(
      Offset(center - 48, 100),
      Offset(center - 100, 235),
      armPaint,
    );

    canvas.drawLine(
      Offset(center + 48, 100),
      Offset(center + 100, 235),
      armPaint,
    );

    // Legs
    final legPaint = Paint()
      ..color = Colors.teal.shade100
      ..strokeWidth = 28
      ..strokeCap = StrokeCap.round;

    canvas.drawLine(
      Offset(center - 23, 245),
      Offset(center - 35, 355),
      legPaint,
    );

    canvas.drawLine(
      Offset(center + 23, 245),
      Offset(center + 35, 355),
      legPaint,
    );
  }

  @override
  bool shouldRepaint(covariant BodyMapPainter oldDelegate) {
    return oldDelegate.selectedArea != selectedArea;
  }
}
