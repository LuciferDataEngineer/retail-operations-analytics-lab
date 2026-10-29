Attribute VB_Name = "RetailOperations"
Option Explicit

' Import into a macro-enabled copy of Retail_Operations.xlsx.
' No external connections, credentials, shell calls, or file deletion.
Public Sub RefreshOperations()
    Dim ws As Worksheet, pt As PivotTable
    Dim oldScreen As Boolean, oldEvents As Boolean
    Dim facts As ListObject
    oldScreen = Application.ScreenUpdating
    oldEvents = Application.EnableEvents
    On Error GoTo Failed
    Set facts = ThisWorkbook.Worksheets("Orders").ListObjects("OrderFacts")
    If facts.DataBodyRange Is Nothing Then Err.Raise vbObjectError + 1, , "OrderFacts has no rows."
    Application.ScreenUpdating = False
    Application.EnableEvents = False
    Application.CalculateFull
    For Each ws In ThisWorkbook.Worksheets
        For Each pt In ws.PivotTables
            pt.PivotCache.Refresh
            pt.RefreshTable
        Next pt
    Next ws
    Application.ScreenUpdating = oldScreen
    Application.EnableEvents = oldEvents
    MsgBox "Formulas recalculated and PivotTables refreshed.", vbInformation
    Exit Sub
Failed:
    Application.ScreenUpdating = oldScreen
    Application.EnableEvents = oldEvents
    MsgBox "Refresh stopped: " & Err.Description, vbExclamation
End Sub

Public Sub RebuildStorePivot()
    Dim facts As ListObject, target As Worksheet, cache As PivotCache, pt As PivotTable
    On Error GoTo Failed
    Set facts = ThisWorkbook.Worksheets("Orders").ListObjects("OrderFacts")
    Set target = ThisWorkbook.Worksheets("Pivot")
    If target.PivotTables.Count > 0 Then
        MsgBox "A PivotTable already exists. Use RefreshOperations.", vbInformation
        Exit Sub
    End If
    Set cache = ThisWorkbook.PivotCaches.Create(SourceType:=xlDatabase, SourceData:=facts.Name)
    Set pt = cache.CreatePivotTable(TableDestination:=target.Range("A6"), TableName:="RevenueByStore")
    With pt
        .PivotFields("Store").Orientation = xlRowField
        .PivotFields("Store").Position = 1
        .AddDataField .PivotFields("Revenue AUD"), "Total revenue AUD", xlSum
        .DataFields(1).NumberFormat = "$#,##0.00"
    End With
    Exit Sub
Failed:
    MsgBox "Pivot creation stopped: " & Err.Description, vbExclamation
End Sub
