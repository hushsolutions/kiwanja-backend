import pandas as pd
from io import BytesIO
from typing import Dict, Any
from fastapi.responses import StreamingResponse
from enum import Enum


class ExportFormat(str, Enum):
    CSV = "csv"
    EXCEL = "excel"
    PDF = "pdf"
    JSON = "json"


class ExportService:
    @staticmethod
    def to_excel(data: Dict[str, Any]) -> StreamingResponse:
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Convert metrics to DataFrames and write to different sheets
            for sheet_name, metrics in data.items():
                df = pd.DataFrame.from_dict(metrics)
                df.to_excel(writer, sheet_name=sheet_name, index=False)

        output.seek(0)
        headers = {
            'Content-Disposition': 'attachment; filename="report.xlsx"'
        }
        return StreamingResponse(
            output,
            media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            headers=headers
        )

    @staticmethod
    def to_csv(data: Dict[str, Any]) -> StreamingResponse:
        output = BytesIO()
        df = pd.DataFrame.from_dict(data)
        df.to_csv(output, index=False)

        output.seek(0)
        headers = {
            'Content-Disposition': 'attachment; filename="report.csv"'
        }
        return StreamingResponse(
            output,
            media_type='text/csv',
            headers=headers
        )

    @staticmethod
    def to_pdf(data: Dict[str, Any]) -> StreamingResponse:
        # Implement PDF generation logic here
        pass

    @staticmethod
    async def export_report(data: Dict[str, Any], format: ExportFormat) -> StreamingResponse:
        export_handlers = {
            ExportFormat.EXCEL: ExportService.to_excel,
            ExportFormat.CSV: ExportService.to_csv,
            ExportFormat.PDF: ExportService.to_pdf,
        }

        handler = export_handlers.get(format)
        if not handler:
            raise ValueError(f"Unsupported export format: {format}")

        return handler(data)
